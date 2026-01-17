import os, zipfile


def unzip_to_folder(zip_path, target_folder):
  os.makedirs(target_folder, exist_ok=True)
  with zipfile.ZipFile(zip_path, "r") as zip_ref:
    zip_ref.extractall(target_folder)
  return target_folder