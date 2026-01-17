from pydantic import BaseModel
from typing import Union, Optional


class UserRegister(BaseModel):
  username: str
  password: Union[str, int]


class UserLogin(BaseModel):
  username: str
  password: Union[str, int]


class UploadZip(BaseModel):
  user_uuid: str
  zip1: str
  zip2: str
  epochs: Optional[int] = 2


class PredictImage(BaseModel):
  modelFilename: str
  image_path: str