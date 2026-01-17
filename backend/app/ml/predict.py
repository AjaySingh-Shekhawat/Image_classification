# backend/app/ml/predict.py

import tensorflow as tf
import numpy as np
import os
import json
import math
from tensorflow.keras.preprocessing import image  # pyright: ignore
from app.config import MODEL_DIR

IMG_SIZE = (224, 224)
_MODEL_CACHE = {}


CONFIDENCE_THRESHOLD = 0.40
MARGIN_THRESHOLD = 0.05


UNKNOWN_FALLBACK = "Unknown"


def safe_float(x: float) -> float:
    try:
        x = float(x)
        if math.isnan(x) or math.isinf(x):
            return 0.0
        return x
    except Exception:
        return 0.0

def normalize(name: str) -> str:
    if not name:
        return ""
    return name.lower().strip().replace(" ", "").replace("_", "")



def softmax_with_temperature(logits, temperature: float):
    logits = logits / max(temperature, 1e-6)
    exp = np.exp(logits - np.max(logits))
    return exp / np.sum(exp)

def predict_image(model_filename: str, image_path: str, user_class_name: str):

    # ----------------------------
    # 1️ Load model
    # ----------------------------
    model_path = os.path.join(MODEL_DIR, model_filename)
    if model_path not in _MODEL_CACHE:
        _MODEL_CACHE[model_path] = tf.keras.models.load_model(model_path)

    model = _MODEL_CACHE[model_path]


    # ----------------------------
    # 2️. Load class names
    # ----------------------------
    classes_path = model_path.replace(".h5", "_classes.json")
    with open(classes_path, "r") as f:
        class_names = json.load(f)["classes"]

    # ----------------------------
    # 3️. Load metadata (optional)
    # ----------------------------
    meta_path = model_path.replace(".h5", "_meta.json")
    temperature = 1.0

    if os.path.exists(meta_path):
        with open(meta_path, "r") as f:
            meta = json.load(f)
            temperature = float(meta.get("temperature", 1.0))

    # ----------------------------
    # 4️. Load & preprocess image
    # ----------------------------
    img = image.load_img(image_path, target_size=IMG_SIZE)
    img_array = image.img_to_array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)

    # ----------------------------
    # 5️. Predict
    # ---------------------------- 
    preds = model.predict(img_array)[0]
    preds = np.nan_to_num(preds, nan=0.0, posinf=0.0, neginf=0.0)
    print("RAW PREDS:", preds)

    # ----------------------------
    # 6.Compute confidence & margin
    # ----------------------------
    top_indices = np.argsort(preds)[-2:]
    best_idx = int(top_indices[1])
    second_idx = int(top_indices[0])

    best_conf = safe_float(preds[best_idx])
    second_conf = safe_float(preds[second_idx])
    margin = best_conf - second_conf

    predicted_class = class_names[best_idx]

    # ----------------------------
    # 7. UNKNOWN LOGIC
    # ----------------------------
    print("DEBUG:", {
        "predicted": predicted_class,
        "best_conf": round(best_conf, 3),
        "second_conf": round(second_conf, 3),
        "margin": round(margin, 3)
    })


    if best_conf < CONFIDENCE_THRESHOLD or margin < MARGIN_THRESHOLD:
        return {
            "predicted_class": "Unknown",
            "confidence": round(best_conf * 100, 2),
            "margin": round(margin, 3),
            "match": False,
            "status": "uncertain",
            "reason": "Low confidence or ambiguous prediction"
        }

    return {
        "predicted_class": predicted_class,
        "confidence": round(best_conf * 100, 2),
        "margin": round(margin, 3),
        "match": normalize(predicted_class) == normalize(user_class_name),
        "status": "match" if normalize(predicted_class) == normalize(user_class_name) else "not_match",
        "reason": (
            "Matched user selected class"
            if normalize(predicted_class) == normalize(user_class_name)
            else "Predicted class does not match user selection"
        )
    }
