// PicoDevBoard.h - pin map and helpers for the PICO Dev Board (ESP32-PICO-D4)
//
// Pin numbers below are taken from the PCB netlist (docs/AUDIT.md, docs/audit/pcb_nets.txt)
// and the ESP32-PICO Series Datasheet v1.5. Arduino board to select: "ESP32 PICO-D4"
// (FQBN esp32:esp32:pico32).
//
// IMPORTANT - silkscreen labels such as "A17" mean GPIO17. Do NOT write A17 in code:
// the Arduino core defines A17 as GPIO27. Use the plain GPIO number (17).
#pragma once

#include <Arduino.h>
#include "PicoDevBoard_IMU.h"

#define PICO_DEV_BOARD_LIB_VERSION "0.1.0"

// ---- On-board peripherals -------------------------------------------------
constexpr uint8_t PICO_LED_PIN    = 2;    // WS2812B-2020 chain DIN (GPIO2 is a strapping pin)
constexpr uint8_t PICO_LED_COUNT  = 4;    // LED1..LED4, powered from +5V (USB VBUS)
constexpr uint8_t PICO_BOOT_PIN   = 0;    // BOOT button to GND, 10k pull-up (R5). Pressed = LOW
constexpr uint8_t PICO_SDA_PIN    = 21;   // I2C SDA -> MPU-6050 and header H1.10
constexpr uint8_t PICO_SCL_PIN    = 22;   // I2C SCL -> MPU-6050 and header H1.7
constexpr uint8_t PICO_IMU_ADDR   = 0x68; // MPU-6050 with AD0 tied to GND
constexpr uint8_t PICO_UART_TX    = 1;    // to CH340C (USB serial), also header H1.9
constexpr uint8_t PICO_UART_RX    = 3;    // from CH340C (USB serial), also header H1.8

// I2C clock. The board has NO external I2C pull-ups (audit F6); the ESP32 core enables the
// internal pull-ups, which are weak, so 100 kHz is used by default.
constexpr uint32_t PICO_I2C_HZ    = 100000;

// Default LED brightness (0-255). Full white on all 4 LEDs can draw ~144 mA (datasheet
// 12 mA per channel); keep it low when powered from a weak USB port.
constexpr uint8_t PICO_LED_DEFAULT_BRIGHTNESS = 40;

// ---- Header pins that need care -------------------------------------------
// Flash pins: wired to the in-package flash. NEVER use (datasheet Table 3). Header H2.3/H2.4.
constexpr uint8_t PICO_FLASH_PINS[]       = {16, 17};
// Input-only pins, no internal pull-ups/pull-downs: 34, 35 (H2), 36, 37, 38, 39 (H1).
constexpr uint8_t PICO_INPUT_ONLY_PINS[]  = {34, 35, 36, 37, 38, 39};
// Strapping pins: their level at reset selects boot mode / flash voltage.
// GPIO12 HIGH at power-up selects 1.8 V flash voltage and the board will not boot.
constexpr uint8_t PICO_STRAPPING_PINS[]   = {0, 2, 5, 12, 15};

// True if a GPIO is safe to use as a general-purpose output on this board.
inline bool picoIsSafeOutput(uint8_t gpio) {
  for (uint8_t p : PICO_FLASH_PINS) if (p == gpio) return false;
  for (uint8_t p : PICO_INPUT_ONLY_PINS) if (p == gpio) return false;
  if (gpio == PICO_UART_TX || gpio == PICO_UART_RX) return false;  // used by USB serial
  return true;
}

// ---- Small helpers --------------------------------------------------------
inline bool picoBootPressed() { return digitalRead(PICO_BOOT_PIN) == LOW; }

// Hue (0-359) to RGB, full saturation/value. Used by the tilt-to-colour demos.
inline void picoHueToRgb(float hue, uint8_t &r, uint8_t &g, uint8_t &b) {
  while (hue < 0) hue += 360.0f;
  while (hue >= 360.0f) hue -= 360.0f;
  float x = 1.0f - fabsf(fmodf(hue / 60.0f, 2.0f) - 1.0f);
  float rf = 0, gf = 0, bf = 0;
  if (hue < 60)       { rf = 1; gf = x; }
  else if (hue < 120) { rf = x; gf = 1; }
  else if (hue < 180) { gf = 1; bf = x; }
  else if (hue < 240) { gf = x; bf = 1; }
  else if (hue < 300) { rf = x; bf = 1; }
  else                { rf = 1; bf = x; }
  r = (uint8_t)(rf * 255); g = (uint8_t)(gf * 255); b = (uint8_t)(bf * 255);
}
