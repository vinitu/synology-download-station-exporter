# Synology Download Station Exporter

A read-only Prometheus exporter for task counts and transfer speeds in Synology Download Station.
It lists tasks with pagination and never exposes task names, URLs, credentials or session IDs.
The DSM account must have access to Download Station. A stopped service or denied login is reported
as `synology_download_station_scrape_success 0`; `/healthz` only checks process liveness.

Set `SYNOLOGY_BASE_URL`, `SYNOLOGY_USERNAME`, and `SYNOLOGY_PASSWORD`. TLS verification is on by
default; use `SYNOLOGY_CA_FILE` for a custom CA. `SYNOLOGY_INSECURE_TLS=true` disables verification
for a trusted network. Serve `/metrics` on port 9800 (override with `PORT`).

Run tests with `python -m unittest discover -s tests`. This code has not yet been verified against
an active Download Station instance. DSM accounts with task-management privileges must be protected:
this exporter uses only list operations but DSM may not offer read-only application privileges.

## Releases

After tests pass on `main`, CI publishes a multi-architecture image with both `sha-<commit>` and `v<major>.<minor>.<patch>` tags, then creates the matching GitHub Release. Pull requests from `major/` or `breaking/` branches bump major; `feature/` or `features/` bump minor; other changes bump patch. A rerun reuses the version already attached to the commit. Existing SHA-pinned deployments remain valid.
