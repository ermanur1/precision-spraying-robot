/*
 * ESP32-CAM vision node  (AI Thinker ESP32-CAM, PSRAM required)
 * -------------------------------------------------------------
 * Captures 96x96 RGB565 frames, runs the int8 TFLite CNN (model_data.h)
 * with ArduTFLite, and sends "classIndex,confidence,sprayFlag\n" to the
 * Arduino Uno over UART2 (GPIO13 TX -> Uno D10, 9600 baud).
 *
 * Spray flag = 1 only if the class is a disease, confidence >= 0.65,
 * and the same class was seen in 3 consecutive frames.
 *
 * Libraries: esp32 board package (esp_camera), ArduTFLite.
 * Board: "AI Thinker ESP32-CAM", PSRAM enabled.
 */
#include "esp_camera.h"
#include <ArduTFLite.h>
#include "model_data.h"          // g_model[] and g_model_len

// ---------- AI Thinker ESP32-CAM pin map ----------
#define PWDN_GPIO_NUM  32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM   0
#define SIOD_GPIO_NUM  26
#define SIOC_GPIO_NUM  27
#define Y9_GPIO_NUM    35
#define Y8_GPIO_NUM    34
#define Y7_GPIO_NUM    39
#define Y6_GPIO_NUM    36
#define Y5_GPIO_NUM    21
#define Y4_GPIO_NUM    19
#define Y3_GPIO_NUM    18
#define Y2_GPIO_NUM     5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM  23
#define PCLK_GPIO_NUM  22

#define IMG_W      96
#define IMG_H      96
#define N_CLASSES  23

constexpr int kArenaSize = 1024 * 1024;   // 1 MB
byte* tensorArena = nullptr;

#define LINK_TX 13
#define LINK_RX 14
HardwareSerial Link(2);

const char* CLASS_NAMES[] = {
  "Apple___Apple_scab",
  "Apple___Black_rot",
  "Apple___Cedar_apple_rust",
  "Apple___healthy",
  "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
  "Corn_(maize)___Common_rust_",
  "Corn_(maize)___Northern_Leaf_Blight",
  "Corn_(maize)___healthy",
  "Pepper__bell___Bacterial_spot",
  "Pepper__bell___healthy",
  "Potato___Early_blight",
  "Potato___Late_blight",
  "Potato___healthy",
  "Tomato_Bacterial_spot",
  "Tomato_Early_blight",
  "Tomato_Late_blight",
  "Tomato_Leaf_Mold",
  "Tomato_Septoria_leaf_spot",
  "Tomato_Spider_mites_Two_spotted_spider_mite",
  "Tomato__Target_Spot",
  "Tomato__Tomato_YellowLeaf__Curl_Virus",
  "Tomato__Tomato_mosaic_virus",
  "Tomato_healthy",
};

bool isHealthy(int idx) {
  return idx == 3 || idx == 7 || idx == 9 || idx == 12 || idx == 22;
}

const float CONF_THRESHOLD = 0.65f;   // raised to cut false alarms
const int   CONFIRM_FRAMES = 3;       // same class N frames before spraying

int lastClass = -1;
int sameCount = 0;

bool initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href  = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn  = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_RGB565;
  config.frame_size   = FRAMESIZE_96X96;
  config.fb_location  = CAMERA_FB_IN_PSRAM;
  config.fb_count     = 1;
  config.grab_mode    = CAMERA_GRAB_LATEST;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    return false;
  }

  sensor_t* s = esp_camera_sensor_get();
  s->set_brightness(s, 1);
  s->set_contrast(s, 1);
  s->set_saturation(s, 1);
  s->set_whitebal(s, 1);
  s->set_awb_gain(s, 1);
  s->set_exposure_ctrl(s, 1);
  s->set_gain_ctrl(s, 1);
  s->set_lenc(s, 1);
  return true;
}

void setup() {
  Serial.begin(115200);
  Link.begin(9600, SERIAL_8N1, LINK_RX, LINK_TX);
  delay(300);
  Serial.println("\n==============================");
  Serial.println("ESP32-CAM vision node starting");
  Serial.println("==============================");

  if (!psramFound()) {
    Serial.println("ERROR: PSRAM not found.");
    while (true) delay(1000);
  }

  tensorArena = (byte*) ps_malloc(kArenaSize);
  if (!tensorArena) {
    Serial.println("ERROR: could not allocate tensor arena in PSRAM.");
    while (true) delay(1000);
  }

  if (!modelInit(g_model, tensorArena, kArenaSize)) {
    Serial.println("ERROR: modelInit failed - increase kArenaSize.");
    while (true) delay(1000);
  }
  Serial.println("Model loaded OK.");

  if (!initCamera()) { while (true) delay(1000); }
  Serial.println("Camera ready OK.");
  Serial.println("Starting detection...\n");
}

void loop() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) { Serial.println("Capture failed"); delay(200); return; }

  const uint8_t* buf = fb->buf;
  int n = IMG_W * IMG_H;
  for (int i = 0; i < n; i++) {
    uint16_t px = (buf[2 * i] << 8) | buf[2 * i + 1];
    uint8_t r5 = (px >> 11) & 0x1F;
    uint8_t g6 = (px >> 5)  & 0x3F;
    uint8_t b5 =  px        & 0x1F;
    uint8_t r8 = (r5 << 3) | (r5 >> 2);
    uint8_t g8 = (g6 << 2) | (g6 >> 4);
    uint8_t b8 = (b5 << 3) | (b5 >> 2);
    modelSetInput(r8 / 255.0f, i * 3 + 0);
    modelSetInput(g8 / 255.0f, i * 3 + 1);
    modelSetInput(b8 / 255.0f, i * 3 + 2);
  }
  esp_camera_fb_return(fb);

  unsigned long t0 = millis();
  bool ok = modelRunInference();
  unsigned long infMs = millis() - t0;
  if (!ok) { Serial.println("Inference failed"); delay(200); return; }

  int best = 0;
  float bestProb = modelGetOutput(0);
  for (int i = 1; i < N_CLASSES; i++) {
    float p = modelGetOutput(i);
    if (p > bestProb) { bestProb = p; best = i; }
  }

  bool diseased  = !isHealthy(best);
  bool confident = bestProb >= CONF_THRESHOLD;

  // frame confirmation: same class must repeat before we act
  if (confident && best == lastClass) sameCount++;
  else sameCount = 1;
  lastClass = best;

  bool act = diseased && confident && (sameCount >= CONFIRM_FRAMES);

  // ---- readable status ----
  Serial.println("------------------------------");
  Serial.print("Class      : "); Serial.println(CLASS_NAMES[best]);
  Serial.print("Confidence : "); Serial.println(bestProb, 2);
  Serial.print("Inference  : "); Serial.print(infMs); Serial.println(" ms");

  if (!diseased) {
    Serial.println("Result     : HEALTHY  - not defected");
    Serial.println("Spray      : OFF");
  } else if (act) {
    Serial.println("Result     : DEFECT DETECTED");
    Serial.println("Spray      : ON  -> sending to Uno");
  } else if (confident) {
    Serial.println("Result     : defect - confirming...");
    Serial.println("Spray      : OFF (waiting for confirm)");
  } else {
    Serial.println("Result     : possible defect, LOW confidence");
    Serial.println("Spray      : OFF (below threshold)");
  }

  // ---- send to Uno: classIndex,confidence,sprayFlag ----
  Link.printf("%d,%.2f,%d\n", best, bestProb, act ? 1 : 0);

  delay(100);
}