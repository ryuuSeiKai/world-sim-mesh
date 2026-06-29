from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "tripo3d" in data["providers"]
    assert "meshy" in data["providers"]


def test_voxelize_creates_job():
    response = client.post(
        "/api/voxelize",
        data={"provider": "tripo3d", "resolution": "16"},
        files={"image": ("test.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png")},
    )
    assert response.status_code == 202
    assert "job_id" in response.json()


def test_get_job_returns_pending():
    response = client.post(
        "/api/voxelize",
        data={"provider": "tripo3d", "resolution": "16"},
        files={"image": ("test.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png")},
    )
    job_id = response.json()["job_id"]
    status_resp = client.get(f"/api/jobs/{job_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] in ("pending", "processing", "failed")


def test_get_nonexistent_job():
    response = client.get("/api/jobs/nonexistent-id")
    assert response.status_code == 200
    assert response.json()["status"] == "not_found"
