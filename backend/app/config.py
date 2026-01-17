import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./db.sqlite")

BASEDIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_DIR = os.path.join(BASEDIR, "static", "uploads")
MODEL_DIR  = os.path.join(BASEDIR, "static", "models")

TRAIN_LOG_DIR = os.path.join(BASEDIR, "static", "training_logs")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TRAIN_LOG_DIR, exist_ok=True)
