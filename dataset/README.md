# Dataset

The model was trained on the **Plant Disease Detection** dataset from Kaggle:

**https://www.kaggle.com/datasets/karagwaanntreasure/plant-disease-detection**

It is not stored in this repository because of its size.

## What we used

- 23 classes across 5 crops: apple, corn (maize), bell pepper, potato and tomato. 18 are diseases and 5 are healthy.
- Split: 70% train, 15% validation, 15% test.
- Test set: 5,357 images. Training ran 782 batches of 32 per epoch, about 25,000 images.

## Expected layout

```
dataset/Dataset/
├── train/<class_name>/*.jpg
├── val/<class_name>/*.jpg
└── test/<class_name>/*.jpg
```

Class folder names must match the list in `ml/test_model.py`. Keras reads them in alphabetical order, and that order is the class index the firmware uses.

## Citation

> Kaggle, "Plant Disease Detection Dataset". Available: https://www.kaggle.com/datasets/karagwaanntreasure/plant-disease-detection (accessed Apr. 23, 2026).

Many of the images originate from the public PlantVillage collection (Hughes & Salathé, 2015). Check the Kaggle page for the dataset's own license and credits before redistributing it.
