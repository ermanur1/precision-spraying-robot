"""
Evaluate a trained model on the test split.

Prints accuracy / precision / recall / F1 and writes:
    results/classification_report.txt   per-class precision, recall, F1
    results/confusion_matrix.csv        raw counts (rows = actual, cols = predicted)

Usage:
    python validation_metrics.py --model crop_disease.h5 --data ../dataset/Dataset
"""
import argparse
import os

import numpy as np
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import ImageDataGenerator

parser = argparse.ArgumentParser()
parser.add_argument("--model", default="crop_disease.h5")
parser.add_argument("--data", default="../dataset/Dataset")
parser.add_argument("--img", type=int, default=224)
parser.add_argument("--outdir", default="results")
args = parser.parse_args()

model = load_model(args.model)
test_data = ImageDataGenerator(rescale=1.0 / 255).flow_from_directory(
    os.path.join(args.data, "test"),
    target_size=(args.img, args.img),
    batch_size=32,
    class_mode="categorical",
    shuffle=False,  # keeps predictions aligned with test_data.classes
)

y_prob = model.predict(test_data)
y_pred = np.argmax(y_prob, axis=1)
y_true = test_data.classes
names = list(test_data.class_indices.keys())

print("Accuracy :", accuracy_score(y_true, y_pred))
print("Precision:", precision_score(y_true, y_pred, average="weighted"))
print("Recall   :", recall_score(y_true, y_pred, average="weighted"))
print("F1       :", f1_score(y_true, y_pred, average="weighted"))

os.makedirs(args.outdir, exist_ok=True)
report = classification_report(y_true, y_pred, target_names=names, digits=4)
print(report)
with open(os.path.join(args.outdir, "classification_report.txt"), "w") as f:
    f.write(report)
cm = confusion_matrix(y_true, y_pred)
np.savetxt(os.path.join(args.outdir, "confusion_matrix.csv"), cm, fmt="%d", delimiter=",")
print("Saved report and confusion matrix to", args.outdir)
