// 05_WiFi_Scan - scan for Wi-Fi networks with the on-board PCB antenna
//
// Prints every network with its signal strength (RSSI). Useful to check the antenna:
// compare the RSSI with a phone or another ESP32 board in the same spot.
// Note: the antenna has no tuning network (docs/AUDIT.md F8); range is not yet measured.

#include <PicoDevBoard.h>
#include <WiFi.h>

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(100);
  Serial.println("05_WiFi_Scan");
}

void loop() {
  Serial.println("Scanning...");
  int n = WiFi.scanNetworks();
  if (n <= 0) {
    Serial.println("No networks found");
  } else {
    Serial.printf("%d networks found\n", n);
    Serial.println(" #  RSSI  CH  Security  SSID");
    for (int i = 0; i < n; i++) {
      Serial.printf("%2d  %4ld  %2ld  %-8s  %s\n", i + 1, (long)WiFi.RSSI(i), (long)WiFi.channel(i),
                    WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? "open" : "secured",
                    WiFi.SSID(i).c_str());
    }
  }
  WiFi.scanDelete();
  Serial.println();
  delay(5000);
}
