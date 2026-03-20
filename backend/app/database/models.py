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
  uuid = Column(String, unique=True, index=True, nullable=False)
  user_uuid = Column(String, ForeignKey("users.uuid"), index=True, nullable=False)
  name = Column(String, nullable=False)
  path = Column(String, nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)

  owner = relationship("User")

class Model(Base):
  __tablename__ = "models"
  id = Column(Integer, primary_key=True, index=True)
  uuid = Column(String, unique=True, index=True, nullable=False)
  user_uuid = Column(String, ForeignKey("users.uuid"), index=True, nullable=False)  # <-- Add FK here
  name = Column(String, nullable=False)
  path = Column(String)
  accuracy = Column(Float, nullable=True)
  created_at = Column(DateTime, default=datetime.utcnow)

  owner = relationship("User", back_populates="models")
