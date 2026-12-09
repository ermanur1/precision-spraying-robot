"""
Convert a Keras .h5 model to an int8-quantized TensorFlow Lite model,
then to a C header for the ESP32-CAM firmware.

Matches the deployed model: int8 weights and activations, float32 input
and output (the firmware feeds normalized 0-1 floats and reads float
probabilities).

Usage:
    python convert_to_tflite.py --h5 crop_disease_96.h5 --calib ../dataset/Dataset/train
    xxd -i model.tflite > model_data.h      # then add alignas(16) as in firmware/
"""
import argparse
import glob
import random

import numpy as np
import tensorflow as tf
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument("--h5", default="crop_disease_96.h5")
parser.add_argument("--out", default="model.tflite")
parser.add_argument("--calib", default="../dataset/Dataset/train", help="images for int8 calibration")
parser.add_argument("--n", type=int, default=300, help="number of calibration images")
args = parser.parse_args()

model = tf.keras.models.load_model(args.h5)
_, H, W, _ = model.input_shape

files = []
for ext in ("jpg", "jpeg", "png", "JPG", "JPEG", "PNG"):
    files += glob.glob(f"{args.calib}/**/*.{ext}", recursive=True)
random.shuffle(files)
files = files[: args.n]


def representative_dataset():
    for f in files:
        img = Image.open(f).convert("RGB").resize((W, H))
        yield [np.expand_dims(np.asarray(img, dtype=np.float32) / 255.0, 0)]


conv = tf.lite.TFLiteConverter.from_keras_model(model)
conv.optimizations = [tf.lite.Optimize.DEFAULT]
conv.representative_dataset = representative_dataset
conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
tflite_model = conv.convert()

with open(args.out, "wb") as f:
    f.write(tflite_model)
print(f"Wrote {args.out} ({len(tflite_model) / 1024:.1f} KB)")
