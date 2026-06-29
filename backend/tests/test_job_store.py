from backend.job_store import JobStore


def test_create_job():
    store = JobStore()
    job_id = store.create()
    assert job_id is not None
    assert store.get(job_id)["status"] == "pending"
    assert store.get(job_id)["result"] is None
    assert store.get(job_id)["error"] is None


def test_update_job_status():
    store = JobStore()
    job_id = store.create()
    store.update(job_id, status="processing")
    assert store.get(job_id)["status"] == "processing"


def test_complete_job():
    store = JobStore()
    job_id = store.create()
    result = {"name": "test", "voxels": []}
    store.complete(job_id, result)
    assert store.get(job_id)["status"] == "done"
    assert store.get(job_id)["result"] == result


def test_fail_job():
    store = JobStore()
    job_id = store.create()
    store.fail(job_id, "something went wrong")
    assert store.get(job_id)["status"] == "failed"
    assert store.get(job_id)["error"] == "something went wrong"


def test_get_nonexistent_job():
    store = JobStore()
    assert store.get("nonexistent") is None
