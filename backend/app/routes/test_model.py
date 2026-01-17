from fastapi import APIRouter, UploadFile, File, Form
import shutil, os
from app.ml.predict import predict_image
from app.config import UPLOAD_DIR

router = APIRouter()

@router.post("/")
async def predict(
    modelFilename: str = Form(...),
    className: str = Form(...),
    file: UploadFile = File(...)
):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    save_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = predict_image(
        model_filename=modelFilename,
        image_path=save_path,
        # className=className
        user_class_name=className
    )

    return {
        "status": result["status"],
        "predicted_class": result["predicted_class"],
        "confidence": result["confidence"],
        "margin": result["margin"],
        "match": result["match"],
        "reason": result["reason"]
    }
