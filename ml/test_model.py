"""
Classify a single leaf image with the trained model.

Usage:
    python test_model.py path/to/leaf.jpg --model crop_disease.h5

Class names follow the alphabetical folder order that Keras'
flow_from_directory used during training (same order as the
ESP32-CAM firmware).
"""
import argparse

import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image

CLASSES = [
    "Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust", "Apple___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight", "Corn_(maize)___healthy",
    "Pepper__bell___Bacterial_spot", "Pepper__bell___healthy",
    "Potato___Early_blight", "Potato___Late_blight", "Potato___healthy",
    "Tomato_Bacterial_spot", "Tomato_Early_blight", "Tomato_Late_blight", "Tomato_Leaf_Mold",
    "Tomato_Septoria_leaf_spot", "Tomato_Spider_mites_Two_spotted_spider_mite",
    "Tomato__Target_Spot", "Tomato__Tomato_YellowLeaf__Curl_Virus",
    "Tomato__Tomato_mosaic_virus", "Tomato_healthy",
]
assert CLASSES == sorted(CLASSES), "class list must match flow_from_directory's sorted order"

parser = argparse.ArgumentParser()
parser.add_argument("image")
parser.add_argument("--model", default="crop_disease.h5")
parser.add_argument("--img", type=int, default=224)
args = parser.parse_args()

model = load_model(args.model)
x = image.img_to_array(image.load_img(args.image, target_size=(args.img, args.img)))
x = np.expand_dims(x, axis=0) / 255.0

probs = model.predict(x)[0]
idx = int(np.argmax(probs))
print(f"Predicted: {CLASSES[idx]}  (confidence {probs[idx]:.2f})")
print("Diseased -> spray" if "healthy" not in CLASSES[idx] else "Healthy -> no spray")
