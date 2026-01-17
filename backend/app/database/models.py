from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database.connection import Base


class User(Base):
  __tablename__ = "users"
  id = Column(Integer, primary_key=True, index=True)
  uuid = Column(String, unique=True, index=True)
  username = Column(String, unique=True, index=True)
  password = Column(String)
  created_at = Column(DateTime, default=datetime.utcnow)

  models = relationship("Model", back_populates="owner")


class Dataset(Base):
  __tablename__ = "datasets"
  id = Column(Integer, primary_key=True, index=True)
  uuid = Column(String, unique=True, index=True)
  user_uuid = Column(String, index=True)
  name = Column(String)
  path = Column(String)
  created_at = Column(DateTime, default=datetime.utcnow)

class Model(Base):
  __tablename__ = "models"
  id = Column(Integer, primary_key=True, index=True)
  uuid = Column(String, unique=True, index=True)
  user_uuid = Column(String, ForeignKey("users.uuid"), index=True)  # <-- Add FK here
  name = Column(String)
  path = Column(String)
  accuracy = Column(Float, nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)

  owner = relationship("User", back_populates="models")
