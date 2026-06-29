import uuid


class JobStore:
    def __init__(self):
        self._jobs = {}

    def create(self):
        job_id = str(uuid.uuid4())
        self._jobs[job_id] = {"status": "pending", "result": None, "error": None}
        return job_id

    def get(self, job_id):
        return self._jobs.get(job_id)

    def update(self, job_id, status):
        if job_id in self._jobs:
            self._jobs[job_id]["status"] = status

    def complete(self, job_id, result):
        if job_id in self._jobs:
            self._jobs[job_id]["status"] = "done"
            self._jobs[job_id]["result"] = result

    def fail(self, job_id, error):
        if job_id in self._jobs:
            self._jobs[job_id]["status"] = "failed"
            self._jobs[job_id]["error"] = error
