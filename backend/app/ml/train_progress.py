import time
import os
import platform
import tensorflow as tf
from threading import Lock
from typing import Dict
from app.ml.train_state import save_state

import threading

TRAIN_PROGRESS: Dict[str, dict] = {}
STOP_TRAINING = {}
PAUSE_TRAINING = {}

_lock = Lock()

def format_training_time(seconds: int) -> str:
    """
    Converts seconds into human-readable training time.
    Example:
    65   -> '1 mins'
    3720 -> '1 hrs 2 mins'
    """
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60

    if hours > 0:
        return f"{hours} hrs {minutes} mins"
    return f"{minutes} mins"


def init_progress(job_id, total_epochs, steps_per_epoch, dataloader=None):
    with _lock:
        STOP_TRAINING.pop(job_id, None)

        # create if missing, do NOT overwrite
        p = TRAIN_PROGRESS.setdefault(job_id, {})

        # preserve start_time if already created
        p.setdefault("start_time", time.time())

        p.update({
            "status": "training",
            "current_epoch": p.get("current_epoch", 0),
            "current_step": p.get("current_step", 0),
            "total_epochs": total_epochs,
            "steps_per_epoch": steps_per_epoch,
            "progress": p.get("progress", 0.0),
            "estimated_total_time": p.get("estimated_total_time"),
            "eta_ready": False,
            "training_time": "0 mins",  
            "dataloader": dataloader or {},

        })



def update_step(job_id, step):
    with _lock:
        p = TRAIN_PROGRESS.get(job_id)
        if not p:
            return

        p["current_step"] = step

        total_epochs = p.get("total_epochs", 0)
        steps_per_epoch = p.get("steps_per_epoch", 0)

        if not total_epochs or not steps_per_epoch:
            return

        completed = ((p.get("current_epoch", 1) - 1) * steps_per_epoch) + step
        total_steps = total_epochs * steps_per_epoch

        p["progress"] = min(1.0, completed / total_steps)


def update_epoch(job_id, epoch):
    with _lock:
        if job_id in TRAIN_PROGRESS:
            TRAIN_PROGRESS[job_id]["current_epoch"] = epoch + 1
            TRAIN_PROGRESS[job_id]["current_step"] = 0

def get_progress(job_id):
    with _lock:
        p = TRAIN_PROGRESS.get(job_id)
        if not p:
            return None
        elapsed_seconds = max(
            0, int(time.time() - p.get("start_time", time.time()))
        )

        # add hardware info
        hardware_info = {
            "gpu": [d.name for d in tf.config.list_physical_devices("GPU")],
            "cpu": os.cpu_count(),
            "platform": platform.platform(),
        }

        return {
            **p,
            "training_time": format_training_time(elapsed_seconds),
            "hardware": hardware_info
        }


def request_stop(job_id):
    with _lock:
        STOP_TRAINING[job_id] = True
        if job_id in TRAIN_PROGRESS:
            TRAIN_PROGRESS[job_id]["status"] = "stopping"

def should_stop(job_id):
    with _lock:
        return STOP_TRAINING.get(job_id, False)

def clear_stop(job_id):
    with _lock:
        STOP_TRAINING.pop(job_id, None)


def update_eta(job_id, avg_step_time):
    with _lock:
        p = TRAIN_PROGRESS.get(job_id)
        if not p:
            return

        steps_per_epoch = p.get("steps_per_epoch", 0)
        total_epochs = p.get("total_epochs", 0)
        cur_epoch = p.get("current_epoch", 0)
        cur_step = p.get("current_step", 0)

        total_steps = total_epochs * steps_per_epoch
        completed_steps = max(0,(cur_epoch - 1) * steps_per_epoch + cur_step)

        #  wait until enough batches are done
        if completed_steps < 1:  # still 0
            p["eta_ready"] = False
            p["eta_seconds"] = None
            return

        remaining_steps = max(0, total_steps - completed_steps)
        eta_seconds = int(remaining_steps * avg_step_time)
        prev = p.get("estimated_total_time")
        if prev:
            total_estimated = int(prev * 0.7 + (total_steps * avg_step_time) * 0.3)
        else:
            total_estimated = int(total_steps * avg_step_time)
        p["estimated_total_time"] = total_estimated
        p["eta_seconds"] = eta_seconds
        p["eta_ready"] = True

#-------------------- resume training ----------------
def request_pause(job_id):
    with _lock:
        PAUSE_TRAINING[job_id] = True
        p = TRAIN_PROGRESS.get(job_id)
        if not p:
            return
        p["status"] = "paused"
        # SAVE STATE FOR RESUME / CRASH RECOVERY
        save_state({
            "job_id": job_id,
            "epoch": p.get("current_epoch", 0),
            "batch_size": p.get("dataloader", {}).get("batch_size"),
            "total_epochs": p.get("total_epochs"),
            "zip1_path": p.get("zip1_path"),
            "zip2_path": p.get("zip2_path"),
            "model_name": p.get("model_name"),
        })

def request_resume(job_id):
    with _lock:
        PAUSE_TRAINING.pop(job_id, None)
        if job_id in TRAIN_PROGRESS:
            TRAIN_PROGRESS[job_id]["status"] = "training"


def should_pause(job_id):
    return PAUSE_TRAINING.get(job_id, False)

