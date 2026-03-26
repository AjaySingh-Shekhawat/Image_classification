from ultralytics import YOLO
import os

def train_yolo_model(job_id,train_dir,epochs,batch_size,model_name):
  model = YOLO("yolov8n.pt") # lightweight
  results = model.train(
    data = train_dir,
    epochs = epochs,
    batch = batch_size,
    imgsz = 640,
  )
  
  save_path = f"models/{model_name}_{job_id}_yolo.pt"
  model.save(save_path)
  return model_name,save_path