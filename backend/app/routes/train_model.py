from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import shutil, os, uuid, zipfile, time
from threading import Thread
from fastapi.responses import FileResponse
from app.ml.export_model import export_model_zip

from app.ml.train import train_model as ml_train_model
from app.config import UPLOAD_DIR
from app.database.connection import SessionLocal
from app.database import models as db_models
from app.ml.train_progress import (
    get_progress,
    request_stop,
    TRAIN_PROGRESS,
    _lock,
)
from app.ml.train_progress import request_pause, request_resume
from app.ml.train_state import load_state



# FIX: NO PREFIX HERE
router = APIRouter(tags=["Training"])

# ---------------- HELPERS ----------------
def _count_images_in_zips(zip_paths):
    total = 0
    for zip_path in zip_paths:
        with zipfile.ZipFile(zip_path, "r") as z:
            total += sum(
                1 for f in z.namelist()
                if f.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".gif"))
            )
    return total

# ---------------- ANALYZE DATASET ----------------
@router.post("/analyze")
async def analyze_dataset(zip1: UploadFile = File(...), zip2: UploadFile = File(...)):
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    zip1_path = os.path.join(UPLOAD_DIR, f"analyze_{uuid.uuid4()}_{zip1.filename}")
    zip2_path = os.path.join(UPLOAD_DIR, f"analyze_{uuid.uuid4()}_{zip2.filename}")

    with open(zip1_path, "wb") as f:
        shutil.copyfileobj(zip1.file, f)
    with open(zip2_path, "wb") as f:
        shutil.copyfileobj(zip2.file, f)

    total_images = _count_images_in_zips([zip1_path, zip2_path])

    os.remove(zip1_path)
    os.remove(zip2_path)

    if total_images == 0:
        raise HTTPException(400, "No images found")

    max_batch_size = max(1, total_images // 2)
    recommended = []
    v = 4
    while v <= min(1024, max_batch_size):
        recommended.append(v)
        v *= 2

    return {
        "total_images": total_images,
        "max_allowed": max_batch_size,
        "recommended_batches": recommended,
        "default_batch": recommended[0] if recommended else 4,
    }


# ---------------- BACKGROUND TRAIN ----------------
def background_train_job(job_id, user_uuid, modelFilename, batch_size, epochs, zip1_path, zip2_path):
    db = SessionLocal()
    try:
        model_filename, model_path = ml_train_model(
            job_id,
            user_uuid,
            zip1_path,
            zip2_path,
            epochs,
            batch_size,
            modelFilename,
        )

        if model_filename:
            db.add(db_models.Model(
                uuid=str(uuid.uuid4()),
                user_uuid=user_uuid,
                name=model_filename,
                path=model_path
            ))
            db.commit()

    except Exception as e:
        print("🔥 TRAINING CRASH:", e)
        import traceback
        traceback.print_exc()

        with _lock:
            if job_id in TRAIN_PROGRESS:
                TRAIN_PROGRESS[job_id].update({
                    "status": "failed",
                    "eta_ready": False
                })


    finally:
        for p in (zip1_path, zip2_path):
            if os.path.exists(p):
                os.remove(p)

# ---------------- UPLOAD & TRAIN ----------------
@router.post("/upload-and-train")
async def upload_and_train(
    user_uuid: str = Form(...),
    modelFilename: str = Form(...),
    batch_size: int = Form(16),
    epochs: int = Form(10),
    zip1: UploadFile = File(...),
    zip2: UploadFile = File(...),
):
    # enforce single training job
    with _lock:
        if any(j.get("status") in ("training", "preparing") for j in TRAIN_PROGRESS.values()):
            raise HTTPException(400, "Another training job is already running")


    job_id = str(uuid.uuid4())
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    zip1_path = os.path.join(UPLOAD_DIR, f"{job_id}_1_{zip1.filename}")
    zip2_path = os.path.join(UPLOAD_DIR, f"{job_id}_2_{zip2.filename}")

    with open(zip1_path, "wb") as f:
        shutil.copyfileobj(zip1.file, f)
    with open(zip2_path, "wb") as f:
        shutil.copyfileobj(zip2.file, f)

    total_images = _count_images_in_zips([zip1_path, zip2_path])
    if total_images == 0:
        raise HTTPException(400, "No images found")

    if batch_size > max(1, total_images // 2):
        raise HTTPException(400, "Batch size too large")

    #---------------- INIT PROGRESS ----------------
    with _lock:
        TRAIN_PROGRESS[job_id] = {
            "status": "preparing",
            "current_epoch": 0,
            "current_step": 0,
            "total_epochs": epochs,
            "steps_per_epoch": None,
            "progress": 0.0,
            "start_time": time.time(),
            "estimated_total_time": None,
            "eta_ready": False,
            "dataloader": {},
            "zip1_path": zip1_path,
            "zip2_path": zip2_path,
            "model_name": modelFilename,
        }

    #----------------------------------------------


    Thread(
        target=background_train_job,
        args=(job_id, user_uuid, modelFilename, batch_size, epochs, zip1_path, zip2_path),
        daemon=True,
    ).start()

    return {"job_id": job_id, "status": "training"}

# ---------------- TRAIN STATUS ----------------
@router.get("/status/{job_id}")
def get_training_status(job_id: str):
    p = TRAIN_PROGRESS.get(job_id)
    if not p:
        return {
            "status": "expired",
            "message": "Server restarted or job finished",
            "eta_ready": False
        }


    start_time = p.get("start_time")
    elapsed_time = int(time.time() - start_time) if start_time else 0

    estimated_total = p.get("estimated_total_time")
    eta = None

    if p.get("eta_ready") and estimated_total:
        eta = max(0, int(estimated_total - elapsed_time))
    if not p.get("eta_ready"):
        eta = None


    return {
        "status": p.get("status"),

        "epoch": p.get("current_epoch", 0),
        "total_epochs": p.get("total_epochs", 0),

        "current_step": p.get("current_step", 0),
        "steps_per_epoch": p.get("steps_per_epoch", 0),

        "elapsed_seconds": elapsed_time,
        "remaining_seconds": eta,
        "estimated_total_seconds": estimated_total,

        "eta_ready": p.get("eta_ready", False),
        "dataloader": p.get("dataloader", {}),
    }
    
#-------------------------------------- download model
@router.get("/download/{model_name}")
def download_model(model_name: str):
    try:
        zip_path = export_model_zip(model_name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found")

    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename=os.path.basename(zip_path)
    )




# ---------------- STOP ----------------
@router.post("/stop/{job_id}")
def stop_training(job_id: str):
    request_stop(job_id)
    return {"status": "stopping"}

#----------------
@router.post("/pause/{job_id}")
def pause_training(job_id: str):
    request_pause(job_id)
    return {"status": "paused"}
@router.post("/resume/{job_id}")
def resume_training(job_id: str):

    state = load_state(job_id)
    if not state:
        raise HTTPException(400, "No training state found")

    with _lock:
        if job_id not in TRAIN_PROGRESS:
            TRAIN_PROGRESS[job_id] = {
                "status": "training",
                "current_epoch": state.get("epoch", 0),
                "total_epochs": state.get("total_epochs"),
                "zip1_path": state.get("zip1_path"),
                "zip2_path": state.get("zip2_path"),
                "model_name": state.get("model_name"),
                "start_time": time.time(),
            }
        else:
            TRAIN_PROGRESS[job_id]["status"] = "training"

    Thread(
        target=background_train_job,
        args=(
            job_id,
            "system",
            state["model_name"],
            state["batch_size"],
            state["total_epochs"],
            state["zip1_path"],
            state["zip2_path"],
        ),
        daemon=True,
    ).start()

    return {"status": "resumed", "job_id": job_id}
