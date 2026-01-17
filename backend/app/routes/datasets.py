from fastapi import APIRouter, UploadFile, Depends, HTTPException
import shutil, os
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database import models
import uuid
from app.config import UPLOAD_DIR


router = APIRouter()


@router.post("/upload")
def upload_dataset(file: UploadFile, user_uuid: str, db: Session = Depends(get_db)):
  save_dir = UPLOAD_DIR
  os.makedirs(save_dir, exist_ok=True)
  save_path = os.path.join(save_dir, file.filename)


  with open(save_path, "wb") as f:
    shutil.copyfileobj(file.file, f)


  new_dataset = models.Dataset(
    uuid=str(uuid.uuid4()),
    user_uuid=user_uuid,
    name=file.filename,
    path=save_path
  )
  db.add(new_dataset)
  db.commit()
  db.refresh(new_dataset)
  return {"message": "Dataset saved", "dataset_uuid": new_dataset.uuid}