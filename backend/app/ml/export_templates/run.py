import tensorflow as tf
import json
import argparse
import numpy as np
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("--image", required=True)
args = parser.parse_args()

model = tf.keras.models.load_model("model/model.h5")

with open("model/classes.json") as f:
    classes = json.load(f)["classes"]

with open("model/config.json") as f:
    config = json.load(f)

img = Image.open(args.image).resize(tuple(config["img_size"]))
img = np.array(img) / 255.0
img = np.expand_dims(img, axis=0)

pred = model.predict(img)[0]
idx = pred.argmax()

print("Prediction:", classes[idx])
