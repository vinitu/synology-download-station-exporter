import unittest
from unittest.mock import patch
import exporter

class FakeClient:
    def __init__(self, session): self.calls = []
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def call(self, api, method, version, params, path):
        assert (api,method,version,path) == ('SYNO.DownloadStation.Task','list',3,'/webapi/DownloadStation/task.cgi')
        if params['offset'] == 0:
            return {'total':2,'tasks':[{'status':'downloading','additional':{'transfer':{'speed_download':42,'speed_upload':3}}}]}
        return {'total':2,'tasks':[{'status':'new_status','additional':{'transfer':{'speed_download':2}}}]}

class Tests(unittest.TestCase):
    def test_pagination_status_and_speed(self):
        with patch.object(exporter, 'Client', FakeClient): data=exporter.collect().decode()
        self.assertIn('synology_download_station_scrape_success 1',data)
        self.assertIn('synology_download_station_tasks{status="downloading"} 1',data)
        self.assertIn('synology_download_station_tasks{status="unknown"} 1',data)
        self.assertIn('synology_download_station_speed_bytes_per_second{direction="download"} 44',data)
    def test_failure_does_not_leak_error(self):
        with patch.object(exporter,'Client',side_effect=RuntimeError('sensitive')): data=exporter.collect().decode()
        self.assertIn('synology_download_station_scrape_success 0',data)
        self.assertNotIn('sensitive',data)
