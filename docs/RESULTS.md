# Extended results

The thesis reports only the overall test metrics (accuracy 94.77%, weighted precision, recall and F1 around 94.7%). Every number below comes from the thesis's own test-set confusion matrix (ML report, Appendix E). Run `ml/results/analyze_confusion_matrix.py` to recompute them.

**Check that the matrix is correct.** The cell counts add up to the 5,357 test images that Keras found. Their diagonal gives an accuracy of 0.947732, exactly the reported number. Weighted recall and F1 also match to four decimals. Note that the "Total (Predicted)" row and the 5,821 grand total printed under the figure in the PDF are wrong. The cells themselves are correct, and `ml/results/confusion_matrix.csv` holds them.

## 1. The spray decision: what matters on the robot

The robot never acts on the exact disease name. It only asks one question: **is this leaf diseased (spray) or healthy (don't spray)?** Folding the 23 classes into those two groups:

| | Predicted diseased | Predicted healthy |
|---|---|---|
| **Actually diseased** (4,293) | 4,270 sprayed correctly | 23 missed |
| **Actually healthy** (1,064) | 12 sprayed needlessly | 1,052 skipped correctly |

| Metric | Value |
|---|---|
| Spray-decision accuracy | **99.35%** |
| Precision (sprays that were justified) | **99.72%** |
| Recall (diseased leaves caught) | **99.46%** |
| Specificity (healthy leaves left alone) | **98.87%** |

Most of the model's 5.2% error comes from confusing one disease with another, and both of those lead to a spray anyway. Only about 0.65% of test images would cause a wrong spray decision. On the prototype, the firmware also requires 65% confidence and three matching frames before it sprays.

## 2. Macro vs weighted averages

| Average | Precision | Recall | F1 |
|---|---|---|---|
| Weighted (reported in thesis) | 0.9478 | 0.9477 | 0.9474 |
| **Macro (every class counted equally)** | **0.9431** | **0.9271** | **0.9341** |

The macro scores are lower because the small classes do worse. Potato healthy has only 23 test images and a recall of 0.70.

## 3. Per-class results

![Per-class F1](images/per_class_f1.png)

| Class | Precision | Recall | F1 | Test images |
|---|---|---|---|---|
| Apple scab | 0.951 | 0.957 | 0.954 | 303 |
| Apple black rot | 0.986 | 0.956 | 0.971 | 298 |
| Apple cedar rust | 0.977 | 0.966 | 0.971 | 264 |
| Apple healthy | 0.945 | 0.974 | 0.959 | 302 |
| Corn Cercospora / gray leaf spot | 0.935 | 0.939 | 0.937 | 246 |
| Corn common rust | 0.996 | 0.993 | 0.995 | 286 |
| Corn northern leaf blight | 0.945 | 0.958 | 0.951 | 286 |
| Corn healthy | 0.996 | 1.000 | 0.998 | 279 |
| Pepper bacterial spot | 0.978 | 0.913 | 0.944 | 149 |
| Pepper healthy | 0.956 | 0.977 | 0.966 | 221 |
| Potato early blight | 0.961 | 0.973 | 0.967 | 150 |
| Potato late blight | 0.905 | 0.887 | 0.896 | 150 |
| Potato healthy | 0.889 | 0.696 | 0.780 | 23 |
| Tomato bacterial spot | 0.945 | 0.969 | 0.957 | 319 |
| Tomato early blight | 0.832 | 0.760 | 0.794 | 150 |
| Tomato late blight | 0.915 | 0.902 | 0.908 | 286 |
| Tomato leaf mold | 0.919 | 0.880 | 0.899 | 142 |
| Tomato Septoria leaf spot | 0.898 | 0.894 | 0.896 | 265 |
| Tomato spider mites | 0.880 | 0.968 | 0.922 | 251 |
| Tomato target spot | 0.928 | 0.910 | 0.919 | 211 |
| Tomato yellow leaf curl virus | 0.971 | 0.988 | 0.979 | 481 |
| Tomato mosaic virus | 1.000 | 0.875 | 0.933 | 56 |
| Tomato healthy | 0.983 | 0.987 | 0.985 | 239 |

## 4. Most common confusions

| Actual → Predicted | Count |
|---|---|
| Corn Cercospora leaf spot → Corn northern leaf blight | 14 |
| Corn northern leaf blight → Corn Cercospora leaf spot | 12 |
| Tomato target spot → Tomato spider mites | 11 |
| Tomato late blight → Tomato early blight | 9 |
| Tomato late blight → Potato late blight | 8 |
| Tomato early blight → Tomato late blight | 8 |

Most mistakes are between look-alike lesions on the same crop. The tomato late blight → potato late blight case is the same pathogen (*Phytophthora infestans*) on a different host. None of these change the spray decision.

![Confusion matrix](images/confusion_matrix.png)

## 5. Training behaviour

| | Value |
|---|---|
| Epochs | 30 (782 steps of 32 images each) |
| Validation accuracy | 80.32% after epoch 1, 92.16% after epoch 5, 94.81% after epoch 30 |
| Final train accuracy and loss | 98.76% / 0.045 |
| Final validation loss | 0.267 (lowest about 0.18 near epoch 7) |
| Test accuracy and loss | 94.77% / 0.265 |

Training accuracy keeps climbing to about 99% while validation loss bottoms out early and then drifts up, with a spike to 0.61 at epoch 27. That is mild overfitting. Early stopping on validation loss and data augmentation are the obvious next steps.

![Training curves](images/training_curves.jpg)

## 6. Model size: thesis model vs deployed model

| | Thesis model (`ml/train_cnn.py`) | Deployed ESP32-CAM model (`ml/edge_model.py`) |
|---|---|---|
| Input | 224 × 224 × 3 | 96 × 96 × 3 |
| Feature extractor | 4 conv layers (32 → 256 filters) | 4 conv layers (16 → 128 filters) |
| Head | Flatten → Dense 512 → Dropout → Dense 23 | Global average pooling → Dense 23 |
| Parameters | 19,275,095 | **100,407 (192× fewer)** |
| Size | about 73.5 MB (float32) | **110.7 KB (int8 TFLite)** |
| Test accuracy | 94.77% | not measured |

The deployed architecture was read directly from the flatbuffer in `firmware/esp32cam_vision/model_data.h`. The int8 weights use float32 input and output, and the input scale is 1/255, matching the firmware's normalization. Its training run was not saved, so its test accuracy is unknown. This is the main gap to close: retrain with `edge_model.py`, evaluate it with `validation_metrics.py --img 96`, and measure inference time on the board (the firmware already prints `Inference : … ms`).
