import zipfile, os


def unzip_file(zip_path, extract_to):
  os.makedirs(extract_to, exist_ok=True)
  with zipfile.ZipFile(zip_path, "r") as zip_ref:
    zip_ref.extractall(extract_to)