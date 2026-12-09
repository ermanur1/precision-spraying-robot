# Computer Vision-Based Precision Pesticide Spraying Robot

A four-wheel mobile robot that drives along crop rows, finds diseased leaves with an on-board CNN, aims a servo-driven nozzle at them and sprays only those plants.

BSc thesis, Electromechanical Engineering, Addis Ababa Science and Technology University (AASTU), June 2026.

<p align="center">
  <img src="docs/images/prototype.jpg" width="48%" alt="Working prototype">
  <img src="docs/images/cad_model.jpg" width="48%" alt="SolidWorks design">
</p>

## Highlights

- **Disease classifier:** 23 classes across apple, corn, pepper, potato and tomato. It reaches **94.77% test accuracy** on 5,357 held-out images.
- **Spray decision:** sorting each leaf into diseased or healthy is **99.35% accurate** on the same test set. Only 12 of 1,064 healthy leaves would be sprayed (details in [`docs/RESULTS.md`](docs/RESULTS.md)).
- **Runs on a microcontroller:** an int8-quantized CNN with **100k parameters (110 KB)** runs on an ESP32-CAM, with no Raspberry Pi or cloud connection.
- **Designed end to end:** SolidWorks design, FEA, load analysis and motor sizing, DC-motor and pump modelling, differential-drive kinematics and dynamics, and a quintic trajectory planner with PID control, simulated in MATLAB/Simulink. The work ends in a built and tested prototype.

## How it works

```
 ESP32-CAM (vision node)                         Arduino Uno (control node)
 ┌───────────────────────────┐   UART 9600     ┌──────────────────────────────┐
 │ 96×96 frame → int8 CNN    │ ──────────────► │ drive (L298N, 4 DC motors)   │
 │ class, confidence         │ "cls,conf,spray"│ obstacle check (HC-SR04)     │
 │ spray = disease AND       │                 │ spray: stop → aim servo →    │
 │   conf ≥ 0.65 AND 3 frames│                 │   pump 1 s → servo back      │
 └───────────────────────────┘                 └──────────────────────────────┘
```

The robot drives forward and avoids obstacles. When the vision node confirms a diseased leaf (65% confidence or more, three frames in a row), the controller stops, turns the nozzle toward the plant, runs the pump, then carries on. A 3-second cooldown stops it spraying the same plant twice.

## Full design vs built prototype

The thesis designs a field-scale robot. A budget prototype was built to prove the pipeline end to end.

| Subsystem | Full design (thesis) | Built prototype |
|---|---|---|
| Compute | Raspberry Pi 4 | ESP32-CAM (vision) + Arduino Uno (control) |
| Vision | 2 × Pi Camera v2, both sides of the row | 1 × ESP32-CAM, one side |
| Model | 224×224 CNN, 19.3 M params | 96×96 int8 CNN, 100k params |
| Navigation | RPLiDAR A1 SLAM + quintic path planning | HC-SR04 obstacle avoidance |
| Drive | 2 × 12 V geared motors (3.5 Nm), BTS7960 | 4 small DC motors, L298N |
| Chassis | 40 kg design, aluminum 6061-T6 | Acrylic 4WD kit chassis |

Navigation, SLAM and the trajectory controller were validated in simulation only. Section 4.6 of the thesis covers this, including the forward-kinematics position estimate, which still needs refinement.

## Repository layout

```
├── ml/                     Model training, evaluation and conversion (Python / TensorFlow)
│   ├── train_cnn.py            224×224 thesis model
│   ├── edge_model.py           96×96 deployed model (architecture recovered from firmware)
│   ├── validation_metrics.py   accuracy / precision / recall / F1 + per-class report
│   ├── test_model.py           classify one image
│   ├── convert_to_tflite.py    .h5 → int8 .tflite (→ C header)
│   └── results/                confusion matrix CSV, per-class metrics, analysis script
├── firmware/
│   ├── esp32cam_vision/        camera + on-device inference (ArduTFLite)
│   └── uno_controller/         motors, obstacle avoidance, servo + pump
├── simulation/             MATLAB parameters + Simulink model (R2024a)
├── cad/                    SolidWorks parts and assemblies
├── dataset/                Dataset link and expected folder layout
└── docs/                   Thesis PDF, ML report, extended results, figures
```

## Quick start

**Classifier**

```bash
cd ml
pip install -r requirements.txt
# download the dataset (see dataset/README.md) into dataset/Dataset/
python train_cnn.py --data ../dataset/Dataset
python validation_metrics.py --model crop_disease.h5 --data ../dataset/Dataset
python test_model.py some_leaf.jpg --model crop_disease.h5
```

**Firmware**

1. Flash `firmware/esp32cam_vision/` to an **AI Thinker ESP32-CAM** with PSRAM enabled. You need the ArduTFLite library.
2. Flash `firmware/uno_controller/` to an **Arduino Uno**.
3. Wire ESP32 GPIO13 to Uno D10 and connect a common ground. The pin map is at the top of each sketch.

**Simulation**

In MATLAB R2024a, run `simulation/robot_parameters.m` first, then open and run `simulation/robot_simulation.slx`.

## Results

| Metric | Value |
|---|---|
| Test accuracy (23 classes) | 94.77% |
| Weighted precision / recall / F1 | 94.78% / 94.77% / 94.74% |
| Macro F1 | 93.41% |
| Diseased-vs-healthy accuracy | 99.35% |
| Final validation accuracy | 94.81% |

<p align="center">
  <img src="docs/images/training_curves.jpg" width="80%" alt="Training curves">
</p>

[`docs/RESULTS.md`](docs/RESULTS.md) has per-class scores, the main confusions, and a size comparison of the two models.

<details>
<summary><b>Engineering design and simulation</b></summary>

**Load analysis and motor sizing (40 kg robot, 0.3 m/s):** total traction force 27.85 N, wheel torque 3.34 Nm (1.67 Nm per motor), 24 RPM wheel speed. A 12 V, 3.5 Nm, 30 W geared motor was selected.

**FEA (SolidWorks Simulation):**

<img src="docs/images/fea_von_mises.jpg" width="60%" alt="FEA">

**Camera-to-nozzle mapping:** θ_servo = 90° + (x_pixel − 320) × 0.097°/px. The 62.2° field of view spread over 640 px maps a leaf's pixel position to a nozzle angle between 45° and 135°.

**Control and simulation:** quintic polynomial trajectories through 11 waypoints (a lawnmower pattern over 4 rows on a 10 × 6 m field), a heading controller and differential-drive mixer, and per-wheel PID control (Kp 1.0, Ki 0.08, Kd 0.02 at 100 Hz). The 300 s mission was simulated in Simulink with a fixed-step RK4 solver at 1 kHz.

<img src="docs/images/simulink_architecture.jpg" width="90%" alt="Simulink model">
<img src="docs/images/trajectory_references.jpg" width="45%" alt="Trajectory references">

**Electronics:** the full circuit (Raspberry Pi, motor drivers, pump relay) was simulated in Proteus.

<img src="docs/images/proteus_circuit.jpg" width="60%" alt="Proteus circuit">
</details>

## Documents

- [Full thesis (PDF)](docs/Group_14_BSc_Thesis.pdf)
- [Machine-learning report (PDF)](docs/ML_Crop_Disease_Detection_Report.pdf)

## Future work

- Train and benchmark the 96×96 edge model properly: test accuracy, confusion matrix, and on-board latency.
- Add the second camera for two-sided coverage, using the pixel-to-angle nozzle aiming from the thesis.
- Port navigation to ROS 2 with real LiDAR SLAM on the Raspberry Pi design.
- Use transfer learning (MobileNet) with augmentation, and collect field images under real lighting.

## My contribution (Ermias Nursefa)

I worked across every part of the project, from concept to the working robot:

- **Mechanical design:** SolidWorks CAD of the chassis, nozzle and sensor mounts, FEA, load analysis and motor sizing.
- **Modelling and simulation:** DC-motor and pump models, robot kinematics and dynamics, trajectory planning and PID control in MATLAB/Simulink.
- **Machine learning:** trained and evaluated the CNN disease classifier, then quantized and deployed it to the ESP32-CAM.
- **Prototype:** assembled and wired the robot, wrote the ESP32-CAM and Arduino firmware, and tested the full detect → aim → spray sequence.

## Team

Group 14, Department of Electromechanical Engineering, AASTU:

- Dagim Wallelign
- Dagmawi Alemayehu
- Ermias Nursefa
- Eyob Adugnaw
- Ezana Getachew

**Advisor:** Mr. Tayachew Fikre

**Acknowledgments:** Natnael Behaylu (CEO, Robox Robotics & AI Center) and Ruhama Tarekegn (Manager, STEM Power FabLab) provided resources for the build.

**Dataset:** [Plant Disease Detection, Kaggle](https://www.kaggle.com/datasets/karagwaanntreasure/plant-disease-detection).
