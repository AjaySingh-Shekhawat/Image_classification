from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database import models
from app.schemas import request as schemas
from app.auth import utils
import uuid
from datetime import timedelta


router = APIRouter()


@router.post("/register", response_model=dict)
def register(user: schemas.UserRegister, db: Session = Depends(get_db)):
  existing_user = db.query(models.User).filter(models.User.username==user.username).first()
  if existing_user:
    raise HTTPException(status_code=400, detail="Username already exists")
  hashed = utils.hash_password(user.password)
  new_user = models.User(uuid=str(uuid.uuid4()), username=user.username, password=hashed)
  db.add(new_user)
  db.commit()
  db.refresh(new_user)
  return {"message": "User registered", "uuid": new_user.uuid}


@router.post("/login", response_model=dict)
def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
  db_user = db.query(models.User).filter(models.User.username==user.username).first()
  if not db_user or not utils.verify_password(user.password, db_user.password):
    raise HTTPException(status_code=401, detail="Invalid credentials")
  token = utils.create_access_token({"sub": db_user.username}, timedelta(minutes=60))
  return {"access_token": token, "token_type": "bearer", "uuid": db_user.uuid}


@router.get("/profile/{username}")
def get_profile(username: str, db: Session = Depends(get_db)):
  user = db.query(models.User).filter(models.User.username==username).first()
  if not user:
    return {"error": "User not found"}
  return {"username": user.username, "uuid": user.uuid}