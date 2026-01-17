import json
import os

def _state_file(job_id):
    return os.path.join("training", f"train_state_{job_id}.json")


def save_state(state: dict):
    os.makedirs("training", exist_ok=True)
    with open(_state_file(state["job_id"]), "w") as f:
        json.dump(state, f)


def load_state(job_id):
    path = _state_file(job_id)
    if not os.path.exists(path):
        return None
    with open(path, "r") as f:
        return json.load(f)


def clear_state(job_id):
    path = _state_file(job_id)
    if os.path.exists(path):
        os.remove(path)
