"""Offline tests for api/server.py endpoints."""

import io
import json
import zipfile


def test_export_counts_unknown_site_once(client):
    urls = ["https://unknown.invalid/guide", "https://modal.com/docs/guide"]
    response = client.post("/export/zip", json={"urls": urls, "cached_only": True})
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        manifest = json.loads(archive.read("manifest.json"))

    assert manifest["unknown_sites"] == 1
    assert manifest["miss"] == 1
    assert manifest["error"] == 1
    assert response.headers["X-Export-Error"] == "1"


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy"}


def test_list_sites(client, server):
    data = client.get("/sites").json()
    assert data["count"] == len(server.load_sites_from_file())
    assert {"id": "modal"} in data["sites"]


def test_content_scrapes_then_caches(client, worker):
    first = client.get("/sites/modal/content", params={"path": "/guide"}).json()
    assert first["from_cache"] is False
    assert first["content"] == "content for modal/guide"

    second = client.get("/sites/modal/content", params={"path": "/guide"}).json()
    assert second["from_cache"] is True
    assert len(worker.scrape_content.calls) == 1


def test_unknown_site_404(client):
    assert client.get("/sites/nope/content").status_code == 404
