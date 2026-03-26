import os

def validate_yolo_dataset(train_dir):
  has_labels  =False
  
  for root, _, files in os.walk(train_dir):
    for f in files:
      if f.endswith('.txt'):
        has_labels = True
        break
  if not has_labels:
    raise ValueError(
      "YOLO requires annonated dataset (.txt files labels missing ).\n"
      "Please upload dataset with YOLO annotations."
    )