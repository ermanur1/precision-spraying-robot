"""
Architecture of the lightweight 96x96 model that runs on the ESP32-CAM.

The deployed firmware does NOT run the 224x224 thesis model (19.3 M parameters,
far too large for a microcontroller). It runs a smaller retrained network whose
training script and .h5 file were not kept. The layers below were recovered
directly from the deployed firmware/esp32cam_vision/model_data.h
(TFLite flatbuffer, int8 weights, float32 input/output) and match it exactly:
100,407 parameters.

Its training hyper-parameters and test accuracy were not recorded, so retrain
with train_edge_model() and evaluate before quoting a number for it.
"""
from tensorflow.keras import layers, models

IMG_SIZE = 96
NUM_CLASSES = 23


def build_edge_model(img_size=IMG_SIZE, num_classes=NUM_CLASSES):
    return models.Sequential([
        layers.Input((img_size, img_size, 3)),
        layers.Conv2D(16, 3, activation="relu"),   # VALID padding, stride 1
        layers.MaxPooling2D(2),
        layers.Conv2D(32, 3, activation="relu"),
        layers.MaxPooling2D(2),
        layers.Conv2D(64, 3, activation="relu"),
        layers.MaxPooling2D(2),
        layers.Conv2D(128, 3, activation="relu"),
        layers.MaxPooling2D(2),
        layers.GlobalAveragePooling2D(),           # replaces Flatten + Dense(512)
        layers.Dense(num_classes, activation="softmax"),
    ])


def train_edge_model(data_dir="../dataset/Dataset", epochs=30, out="crop_disease_96.h5"):
    import os
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    gen = ImageDataGenerator(rescale=1.0 / 255)
    kw = dict(target_size=(IMG_SIZE, IMG_SIZE), batch_size=32, class_mode="categorical")
    train = gen.flow_from_directory(os.path.join(data_dir, "train"), **kw)
    val = gen.flow_from_directory(os.path.join(data_dir, "val"), **kw)
    model = build_edge_model()
    model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=epochs)
    model.save(out)
    return model


if __name__ == "__main__":
    m = build_edge_model()
    m.summary()  # Total params: 100,407
