/*
 * TomatoGuard ESP32 firmware — USB serial to Raspberry Pi (no Wi-Fi required).
 *
 * Plug the ESP32 into the Pi with a USB DATA cable.
 * Every SAMPLE_MS the board prints one JSON line. The Pi bridge
 * (backend/serial_bridge.py) POSTs that line to http://127.0.0.1:8000/api/readings
 *
 * Adjust pin numbers to match your wiring.
 * MQ sensors need their heater warm-up (a few minutes after power-on).
 */
#include <ArduinoJson.h>
#include <DHT.h>
#include <Wire.h>
#include <Adafruit_MLX90614.h>

#define DHTPIN 4
#define DHTTYPE DHT22
#define MQ135_PIN 34
#define MQ9_PIN 35

const unsigned long SAMPLE_MS = 60000;  // 1 minute, matches the dashboard
const char* UNIT_ID = "unitA";
const char* DEVICE_ID = "esp32-01";

DHT dht(DHTPIN, DHTTYPE);
Adafruit_MLX90614 mlx;
unsigned long seq = 0;
unsigned long lastSample = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  dht.begin();
  Wire.begin();
  mlx.begin();
  analogReadResolution(12);  // 0-4095
}

void loop() {
  unsigned long now = millis();
  if (now - lastSample < SAMPLE_MS && seq > 0) {
    delay(50);
    return;
  }
  lastSample = now;
  seq += 1;

  float temperature_c = dht.readTemperature();
  float humidity_rh = dht.readHumidity();
  int mq135_raw = analogRead(MQ135_PIN);
  int mq9_raw = analogRead(MQ9_PIN);
  float object_temp_c = mlx.readObjectTempC();
  float mlx_ambient_c = mlx.readAmbientTempC();

  StaticJsonDocument<512> doc;
  doc["schema_version"] = 1;
  doc["unit_id"] = UNIT_ID;
  doc["device_id"] = DEVICE_ID;
  doc["seq"] = seq;
  doc["data_source"] = "device";

  bool dht_ok = !isnan(temperature_c) && !isnan(humidity_rh);
  bool mlx_ok = !isnan(object_temp_c) && !isnan(mlx_ambient_c);

  if (dht_ok) {
    doc["temperature_c"] = temperature_c;
    doc["humidity_rh"] = humidity_rh;
  }
  doc["mq135_raw"] = mq135_raw;
  doc["mq9_raw"] = mq9_raw;
  if (mlx_ok) {
    doc["object_temp_c"] = object_temp_c;
    doc["mlx_ambient_c"] = mlx_ambient_c;
  }

  JsonObject status = doc["sensor_status"].to<JsonObject>();
  status["dht11"] = dht_ok ? "ok" : "missing";
  status["mq135"] = "ok";
  status["mq9"] = "ok";
  status["mlx90614"] = mlx_ok ? "ok" : "missing";

  serializeJson(doc, Serial);
  Serial.println();
}
