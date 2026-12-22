// 06_Web_Dashboard - live motion dashboard on your phone, LED control from the browser
//
// The board starts its own Wi-Fi access point:
//   SSID:     PICO-DevBoard-XXXX   (XXXX = last 4 hex digits of the MAC address)
//   Password: picodevboard          (change AP_PASSWORD below)
// Connect your phone, then open http://192.168.4.1
//
// Modes: "Tilt" - LEDs follow the board's tilt (as in 04_Tilt_Color)
//        "Colour" - pick a colour on the page
// To join your own network instead, fill in STA_SSID / STA_PASSWORD.
// Uses only libraries included with the ESP32 core plus Adafruit NeoPixel.

#include <PicoDevBoard.h>
#include <Adafruit_NeoPixel.h>
#include <WiFi.h>
#include <WebServer.h>

const char *AP_PASSWORD  = "picodevboard";  // at least 8 characters
const char *STA_SSID     = "";              // leave empty to use access-point mode
const char *STA_PASSWORD = "";

PicoIMU imu;
bool imuOk = false;
Adafruit_NeoPixel leds(PICO_LED_COUNT, PICO_LED_PIN, NEO_GRB + NEO_KHZ800);
WebServer server(80);

PicoIMUData last = {};
float roll = 0, pitch = 0;
bool tiltMode = true;
uint8_t userR = 0, userG = 120, userB = 255, userBright = PICO_LED_DEFAULT_BRIGHTNESS;

const char PAGE[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PICO Dev Board</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#101418;color:#e8eef2}
header{padding:16px 20px;background:#18202a;font-weight:600}
main{padding:16px;display:grid;gap:14px;max-width:520px;margin:auto}
.card{background:#18202a;border-radius:12px;padding:14px}
.angles{display:flex;justify-content:space-around;font-size:28px;font-variant-numeric:tabular-nums}
.angles small{display:block;font-size:12px;color:#8aa0b0;text-align:center}
#board{width:140px;height:70px;margin:18px auto;border-radius:8px;background:#2b6cb0;
 transition:transform .15s linear;box-shadow:0 0 18px #2b6cb088}
table{width:100%;font-variant-numeric:tabular-nums}td:last-child{text-align:right}
button{background:#2b3a4a;color:#e8eef2;border:0;border-radius:8px;padding:10px 14px;font-size:15px}
button.on{background:#2b6cb0}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#err{color:#f6ad55;font-size:13px}
</style></head><body>
<header>PICO Dev Board &mdash; live motion</header>
<main>
<div class="card"><div id="board"></div>
 <div class="angles"><div><span id="roll">--</span>&deg;<small>roll</small></div>
 <div><span id="pitch">--</span>&deg;<small>pitch</small></div></div></div>
<div class="card"><table>
 <tr><td>Accel X / Y / Z (g)</td><td id="acc">--</td></tr>
 <tr><td>Gyro X / Y / Z (&deg;/s)</td><td id="gyr">--</td></tr>
 <tr><td>IMU die temperature (&deg;C)</td><td id="tmp">--</td></tr>
 <tr><td>Wi-Fi RSSI (dBm, station mode)</td><td id="rssi">--</td></tr>
</table><div id="err"></div></div>
<div class="card"><div class="row">
 <button id="mTilt" onclick="setMode('tilt')">Tilt</button>
 <button id="mCol" onclick="setMode('color')">Colour</button>
 <input type="color" id="col" value="#0078ff" oninput="sendColor()">
 <input type="range" id="br" min="0" max="255" value="40" oninput="sendColor()">
</div></div>
</main>
<script>
const $=id=>document.getElementById(id);
function setMode(m){fetch('/led?mode='+m).then(poll);}
function sendColor(){const c=$('col').value;
 fetch('/led?mode=color&r='+parseInt(c.substr(1,2),16)+'&g='+parseInt(c.substr(3,2),16)+
 '&b='+parseInt(c.substr(5,2),16)+'&br='+$('br').value);}
function f(v,n){return v.toFixed(n);}
function poll(){fetch('/data').then(r=>r.json()).then(d=>{
 $('err').textContent=d.imu?'':'MPU-6050 not detected';
 $('roll').textContent=f(d.roll,1);$('pitch').textContent=f(d.pitch,1);
 $('board').style.transform='rotateX('+(-d.pitch)+'deg) rotate('+d.roll+'deg)';
 $('acc').textContent=f(d.ax,2)+' / '+f(d.ay,2)+' / '+f(d.az,2);
 $('gyr').textContent=f(d.gx,1)+' / '+f(d.gy,1)+' / '+f(d.gz,1);
 $('tmp').textContent=f(d.t,1);$('rssi').textContent=d.rssi===null?'n/a (AP mode)':d.rssi;
 $('mTilt').className=d.tilt?'on':'';$('mCol').className=d.tilt?'':'on';
}).catch(()=>{$('err').textContent='connection lost';});}
setInterval(poll,200);poll();
</script></body></html>)HTML";

void handleData() {
  char json[320];
  String rssi = (WiFi.getMode() & WIFI_STA) && WiFi.isConnected() ? String(WiFi.RSSI()) : "null";
  snprintf(json, sizeof(json),
           "{\"imu\":%s,\"roll\":%.2f,\"pitch\":%.2f,\"ax\":%.3f,\"ay\":%.3f,\"az\":%.3f,"
           "\"gx\":%.2f,\"gy\":%.2f,\"gz\":%.2f,\"t\":%.2f,\"rssi\":%s,\"tilt\":%s}",
           imuOk ? "true" : "false", roll, pitch, last.ax, last.ay, last.az, last.gx, last.gy,
           last.gz, last.tempC, rssi.c_str(), tiltMode ? "true" : "false");
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", json);
}

void handleLed() {
  if (server.hasArg("mode")) tiltMode = server.arg("mode") == "tilt";
  if (server.hasArg("r")) userR = constrain(server.arg("r").toInt(), 0, 255);
  if (server.hasArg("g")) userG = constrain(server.arg("g").toInt(), 0, 255);
  if (server.hasArg("b")) userB = constrain(server.arg("b").toInt(), 0, 255);
  if (server.hasArg("br")) userBright = constrain(server.arg("br").toInt(), 0, 255);
  server.send(200, "text/plain", "ok");
}

void startWiFi() {
  if (strlen(STA_SSID) > 0) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(STA_SSID, STA_PASSWORD);
    Serial.printf("Connecting to %s", STA_SSID);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) {
      delay(250);
      Serial.print('.');
    }
    Serial.println();
    if (WiFi.status() == WL_CONNECTED) {
      Serial.printf("Open http://%s\n", WiFi.localIP().toString().c_str());
      return;
    }
    Serial.println("Could not connect, starting access point instead");
  }
  uint8_t mac[6];
  WiFi.mode(WIFI_AP);
  WiFi.softAPmacAddress(mac);
  char ssid[32];
  snprintf(ssid, sizeof(ssid), "PICO-DevBoard-%02X%02X", mac[4], mac[5]);
  WiFi.softAP(ssid, AP_PASSWORD);
  Serial.printf("Access point \"%s\", password \"%s\"\n", ssid, AP_PASSWORD);
  Serial.printf("Open http://%s\n", WiFi.softAPIP().toString().c_str());
}

void updateLeds() {
  uint8_t r, g, b;
  if (tiltMode && imuOk) {
    leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
    for (uint8_t i = 0; i < PICO_LED_COUNT; i++) {
      picoHueToRgb(roll + 180.0f + i * 15.0f, r, g, b);
      leds.setPixelColor(i, leds.Color(r, g, b));
    }
  } else {
    leds.setBrightness(userBright);
    for (uint8_t i = 0; i < PICO_LED_COUNT; i++) leds.setPixelColor(i, leds.Color(userR, userG, userB));
  }
  leds.show();
}

void setup() {
  Serial.begin(115200);
  leds.begin();
  leds.clear();
  leds.show();
  imuOk = imu.begin();
  if (imuOk) imu.calibrateGyro();
  Serial.printf("06_Web_Dashboard, MPU-6050 %s\n", imuOk ? "OK" : "NOT FOUND");
  startWiFi();
  server.on("/", [] { server.send_P(200, "text/html", PAGE); });
  server.on("/data", handleData);
  server.on("/led", handleLed);
  server.begin();
}

void loop() {
  server.handleClient();
  static uint32_t lastSample = 0;
  if (millis() - lastSample >= 20) {
    lastSample = millis();
    if (imuOk && imu.read(last)) {
      roll  = 0.85f * roll  + 0.15f * PicoIMU::roll(last);
      pitch = 0.85f * pitch + 0.15f * PicoIMU::pitch(last);
    }
    updateLeds();
  }
}
