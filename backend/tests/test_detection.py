"""Integration tests for detection endpoints."""
from io import BytesIO

from fastapi.testclient import TestClient


class TestDetectionEndpoints:
    def test_list_detections_structure(self, client: TestClient):
        """List endpoint returns expected JSON structure."""
        resp = client.get("/api/detections")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "items" in data
        assert isinstance(data["items"], list)

    def test_get_nonexistent_detection(self, client: TestClient):
        resp = client.get("/api/detections/99999")
        assert resp.status_code == 404

    def test_file_proxy_rejects_invalid_category(self, client: TestClient):
        resp = client.get("/api/files/etc/shadow")
        assert resp.status_code == 404

    def test_file_proxy_rejects_path_traversal(self, client: TestClient):
        resp = client.get("/api/files/uploads/../../../etc/passwd")
        assert resp.status_code in (400, 404)
