
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database import models
import os
import json

router = APIRouter()
router = APIRouter(tags=["Dashboard"])


@router.get("/models/{user_uuid}")
def get_user_models(user_uuid: str, db: Session = Depends(get_db)):
    models_list = db.query(models.Model)\
        .filter(models.Model.user_uuid == user_uuid)\
        .all()

    result = []

    for m in models_list:
        #  build json paths
        meta_path = m.path.replace(".h5", "_meta.json")
        classes_path = m.path.replace(".h5", "_classes.json")

        metadata = {}

        #  read meta.json
        if os.path.exists(meta_path):
            with open(meta_path, "r") as f:
                metadata = json.load(f)

        #  read classes.json
        if os.path.exists(classes_path):
            with open(classes_path, "r") as f:
                metadata["classes"] = json.load(f)

        #  final response
        result.append({
            "uuid": m.uuid,
            "name": m.name,
            "path": m.path,
            "created_at": m.created_at.isoformat(),
            "metadata": metadata,
            "total_training_seconds": metadata.get("total_training_seconds",0),
            "hardware": metadata.get("hardware"),
            "data_size": metadata.get("data_size"),
            "model_complexity": metadata.get("model_complexity")
        })

    return {"models": result}


#----------------- delete 
from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session
import os

from app.database.connection import get_db
from app.database import models as db_models


@router.delete("/models/{model_uuid}")
def delete_model(model_uuid: str, db: Session = Depends(get_db)):
    model = db.query(db_models.Model).filter(
        db_models.Model.uuid == model_uuid
    ).first()

    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    # ---- delete model files ----
    files = [
        model.path,
        model.path.replace(".h5", "_classes.json"),
        model.path.replace(".h5", "_meta.json"),
    ]

    for f in files:
        if f and os.path.exists(f):
            os.remove(f)

    # ---- delete DB record ----
    db.delete(model)
    db.commit()

    return {"status": "deleted"}
