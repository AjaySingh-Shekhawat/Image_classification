from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database import models
from app.schemas.request import UserRegister, UserLogin
import uuid


router = APIRouter()


@router.post("/register")
def register(request: UserRegister, db: Session = Depends(get_db)):
  existing = db.query(models.User).filter(models.User.username == request.username).first()
  if existing:
    raise HTTPException(status_code=400, detail="Username already exists")


  new_user = models.User(
  uuid=str(uuid.uuid4()),
  username=request.username,
  password=str(request.password)
  )
  db.add(new_user)
  db.commit()
  db.refresh(new_user)
  return {"message": "User registered", "uuid": new_user.uuid}


@router.post("/login")
def login(request: UserLogin, db: Session = Depends(get_db)):
  user = db.query(models.User).filter(models.User.username == request.username).first()
  if not user or user.password != str(request.password):
    raise HTTPException(status_code=401, detail="Invalid credentials")
  return {"message": "Login successful", "uuid": user.uuid}