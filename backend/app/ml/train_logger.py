import json
import os
import numpy as np
from app.config import TRAIN_LOG_DIR


def _to_python_type(value):
    """
    Convert numpy / tf types to native Python types
    """
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    return value


def sanitize_for_json(obj):
    """
    Recursively sanitize objects for JSON serialization
    """
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    else:
        return _to_python_type(obj)


def save_training_log(model_name, history, model_type="cnn"):
    os.makedirs(TRAIN_LOG_DIR, exist_ok=True)

    log_path = os.path.join(
        TRAIN_LOG_DIR,
        model_name.replace(".h5", "_training_log.json")
    )

    log_data = {
        "model_name": model_name,
        "model_type": model_type,
    }

    # ✅ Only for CNN / MobileNet
    if model_type != "yolo" and history is not None:
        clean_history = sanitize_for_json(history.history)
        log_data["history"] = clean_history
    else:
        # YOLO case
        log_data["history"] = "YOLO training (no keras history available)"

    with open(log_path, "w") as f:
        json.dump(log_data, f, indent=2)