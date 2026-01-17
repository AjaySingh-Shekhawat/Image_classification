import os
import json
from tensorflow.keras.models import load_model
from app.config import MODEL_DIR


os.makedirs(MODEL_DIR, exist_ok=True)


def save_model(model, model_name):
  path = os.path.join(MODEL_DIR, model_name)
  model.save(path)
  return path


def save_class_map(class_map: dict, model_name: str):
  base = os.path.splitext(model_name)[0]
  json_path = os.path.join(MODEL_DIR, f"{base}_classes.json")
  with open(json_path, "w", encoding="utf-8") as f:
    json.dump(class_map, f)
  return json_path


def load_trained_model(model_name):
  model_path = os.path.join(MODEL_DIR, model_name)
  if not os.path.exists(model_path):
    return None, None
  model = load_model(model_path)
  base = os.path.splitext(model_name)[0]
  json_path = os.path.join(MODEL_DIR, f"{base}_classes.json")
  class_map = None
  if os.path.exists(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
      class_map = json.load(f)
  return model, class_map