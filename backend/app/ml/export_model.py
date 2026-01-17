import os
import zipfile
import shutil
import tempfile
from app.config import MODEL_DIR

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_TEMPLATES = os.path.join(BASE_DIR, "export_templates")


def export_model_zip(model_filename: str):
    model_path = os.path.join(MODEL_DIR, model_filename)
    base = model_path.replace(".h5", "")

    if not os.path.exists(model_path):
        raise FileNotFoundError("Model not found")

    tmp_dir = tempfile.mkdtemp(prefix="export_")

    # model folder
    model_dir = os.path.join(tmp_dir, "model")
    os.makedirs(model_dir, exist_ok=True)

    shutil.copy(model_path, os.path.join(model_dir, "model.h5"))
    shutil.copy(base + "_classes.json", os.path.join(model_dir, "classes.json"))
    meta_path = base + "_meta.json"
    if os.path.exists(meta_path):
        shutil.copy(meta_path, os.path.join(model_dir, "meta.json"))


    # copy templates
    shutil.copy(os.path.join(EXPORT_TEMPLATES, "run.py"), tmp_dir)
    shutil.copy(os.path.join(EXPORT_TEMPLATES, "requirements.txt"), tmp_dir)
    shutil.copy(os.path.join(EXPORT_TEMPLATES, "README.md"), tmp_dir)

    zip_path = base + "_export.zip"

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(tmp_dir):
            for file in files:
                full = os.path.join(root, file)
                zipf.write(full, arcname=full.replace(tmp_dir + os.sep, ""))

    shutil.rmtree(tmp_dir)
    return zip_path
