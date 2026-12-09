"""
Train the 23-class crop disease CNN (224x224 input).

This is the model reported in the thesis (Chapter 5) and the ML report:
test accuracy 94.77% on 5,357 held-out images.

Usage:
    python train_cnn.py --data ../dataset/Dataset --out crop_disease.h5

The dataset folder must contain train/, val/ and test/ sub-folders,
each with one sub-folder per class (see dataset/README.md).
"""
import argparse
import os

import matplotlib.pyplot as plt
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator

# ------------------------------------------------------------------
# 1. Arguments
# ------------------------------------------------------------------
parser = argparse.ArgumentParser(description="Train the crop disease CNN")
parser.add_argument("--data", default="../dataset/Dataset", help="folder with train/ val/ test/")
parser.add_argument("--out", default="crop_disease.h5", help="where to save the trained model")
parser.add_argument("--epochs", type=int, default=30)
parser.add_argument("--batch", type=int, default=32)
parser.add_argument("--img", type=int, default=224)
args = parser.parse_args()

train_path = os.path.join(args.data, "train")
val_path = os.path.join(args.data, "val")
test_path = os.path.join(args.data, "test")

classes = sorted(os.listdir(train_path))
NUM_CLASSES = len(classes)
print("Number of classes:", NUM_CLASSES)

# ------------------------------------------------------------------
# 2. Data (pixels rescaled to 0-1, no augmentation)
# ------------------------------------------------------------------
datagen = ImageDataGenerator(rescale=1.0 / 255)
common = dict(target_size=(args.img, args.img), batch_size=args.batch, class_mode="categorical")

train_data = datagen.flow_from_directory(train_path, **common)
val_data = datagen.flow_from_directory(val_path, **common)
test_data = datagen.flow_from_directory(test_path, shuffle=False, **common)  # fixed order for evaluation

# ------------------------------------------------------------------
# 3. Model: 4 conv blocks -> dense 512 -> dropout -> softmax
# ------------------------------------------------------------------
model = models.Sequential([
    layers.Conv2D(32, (3, 3), activation="relu", input_shape=(args.img, args.img, 3)),
    layers.MaxPooling2D(2, 2),
    layers.Conv2D(64, (3, 3), activation="relu"),
    layers.MaxPooling2D(2, 2),
    layers.Conv2D(128, (3, 3), activation="relu"),
    layers.MaxPooling2D(2, 2),
    layers.Conv2D(256, (3, 3), activation="relu"),
    layers.MaxPooling2D(2, 2),
    layers.Flatten(),
    layers.Dense(512, activation="relu"),
    layers.Dropout(0.5),
    layers.Dense(NUM_CLASSES, activation="softmax"),
])
model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
model.summary()

# ------------------------------------------------------------------
# 4. Train and evaluate
# ------------------------------------------------------------------
history = model.fit(train_data, validation_data=val_data, epochs=args.epochs)

test_loss, test_acc = model.evaluate(test_data)
print(f"\nTest accuracy: {test_acc:.4f}")
print(f"Test loss:     {test_loss:.4f}")

# ------------------------------------------------------------------
# 5. Curves and save
# ------------------------------------------------------------------
plt.figure(figsize=(12, 5))
plt.subplot(1, 2, 1)
plt.plot(history.history["accuracy"]); plt.plot(history.history["val_accuracy"])
plt.title("Training vs validation accuracy"); plt.xlabel("Epoch"); plt.ylabel("Accuracy")
plt.legend(["Train", "Validation"])
plt.subplot(1, 2, 2)
plt.plot(history.history["loss"]); plt.plot(history.history["val_loss"])
plt.title("Training vs validation loss"); plt.xlabel("Epoch"); plt.ylabel("Loss")
plt.legend(["Train", "Validation"])
plt.tight_layout()
plt.savefig("training_curves.png", dpi=150)

model.save(args.out)
print("Model saved to", args.out)
