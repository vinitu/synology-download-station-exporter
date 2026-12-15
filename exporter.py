"""Read-only Prometheus exporter for Synology Download Station tasks."""
import collections
import logging
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from client import Client

LOG = logging.getLogger('synology-download-exporter')
STATUSES = ('waiting', 'downloading', 'paused', 'finishing', 'finished', 'hash_checking', 'seeding', 'filehosting_waiting', 'extracting', 'error', 'unknown')


def collect():
    start = time.monotonic()
    lines = ['# HELP synology_download_station_scrape_success Whether the DSM scrape succeeded.',
             '# TYPE synology_download_station_scrape_success gauge']
    try:
        tasks = []
        with Client('DownloadStation') as client:
            offset = 0
            while True:
                data = client.call('SYNO.DownloadStation.Task', 'list', 3,
                                   {'offset':offset, 'limit':100, 'additional':'transfer'},
                                   path='/webapi/DownloadStation/task.cgi')
                batch = data.get('tasks', [])
                tasks.extend(batch)
                offset += len(batch)
                if not batch or offset >= int(data.get('total', offset)):
                    break
        counts = collections.Counter(t.get('status') if t.get('status') in STATUSES else 'unknown' for t in tasks)
        rates = {'download': 0, 'upload': 0}
        for task in tasks:
            transfer = task.get('additional', {}).get('transfer') or {}
            for direction in rates:
                value = transfer.get('speed_' + direction, 0)
                if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
                    rates[direction] += value
        lines += ['synology_download_station_scrape_success 1',
                  '# HELP synology_download_station_tasks Download tasks by status.',
                  '# TYPE synology_download_station_tasks gauge']
        lines += [f'synology_download_station_tasks{{status="{s}"}} {counts[s]}' for s in STATUSES]
        lines += ['# HELP synology_download_station_speed_bytes_per_second Total task transfer speed.',
                  '# TYPE synology_download_station_speed_bytes_per_second gauge']
        lines += [f'synology_download_station_speed_bytes_per_second{{direction="{d}"}} {value}' for d, value in rates.items()]
    except Exception as exc:
        LOG.warning('DSM scrape failed: %s', type(exc).__name__)
        lines.append('synology_download_station_scrape_success 0')
    lines += ['# HELP synology_download_station_scrape_duration_seconds DSM scrape duration in seconds.',
              '# TYPE synology_download_station_scrape_duration_seconds gauge',
              f'synology_download_station_scrape_duration_seconds {time.monotonic()-start:.6f}']
    return ('\n'.join(lines)+'\n').encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/healthz': body, status = b'ok\n', 200
        elif self.path == '/metrics': body, status = collect(), 200
        else: body, status = b'not found\n', 404
        self.send_response(status)
        self.send_header('Content-Type', 'text/plain; version=0.0.4; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, format, *args):
        return

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    ThreadingHTTPServer(('0.0.0.0', int(os.getenv('PORT','9800'))), Handler).serve_forever()
