// PicoDevBoard_IMU.h - minimal MPU-6050 driver (no external library needed)
//
// Register addresses and scale factors were cross-checked against the Adafruit_MPU6050
// library (v2.2.9). TODO: re-check against the official TDK register map RM-MPU-6000A-00.
#pragma once

#include <Arduino.h>
#include <Wire.h>

struct PicoIMUData {
  float ax, ay, az;   // acceleration in g (+-2 g range)
  float gx, gy, gz;   // angular rate in deg/s (+-250 dps range)
  float tempC;        // die temperature in deg C (not ambient)
};

class PicoIMU {
 public:
  // Starts I2C on the board pins and configures the sensor. Returns false if the
  // MPU-6050 does not answer or WHO_AM_I is not 0x68.
  bool begin(TwoWire &wire = Wire, uint8_t address = 0x68);
  uint8_t whoAmI();
  bool read(PicoIMUData &out);
  // Average gyro offset at rest; call while the board is not moving.
  bool calibrateGyro(uint16_t samples = 200);

  // Tilt angles from the accelerometer only (degrees). Good for slow tilting; not valid
  // during fast motion or free fall.
  static float roll(const PicoIMUData &d);
  static float pitch(const PicoIMUData &d);

  // Register addresses (MPU-6050)
  static constexpr uint8_t REG_SMPLRT_DIV   = 0x19;
  static constexpr uint8_t REG_CONFIG       = 0x1A;
  static constexpr uint8_t REG_GYRO_CONFIG  = 0x1B;
  static constexpr uint8_t REG_ACCEL_CONFIG = 0x1C;
  static constexpr uint8_t REG_ACCEL_XOUT_H = 0x3B;
  static constexpr uint8_t REG_PWR_MGMT_1   = 0x6B;
  static constexpr uint8_t REG_WHO_AM_I     = 0x75;
  static constexpr uint8_t WHO_AM_I_VALUE   = 0x68;

 private:
  bool writeReg(uint8_t reg, uint8_t value);
  bool readRegs(uint8_t reg, uint8_t *buf, size_t len);
  TwoWire *_wire = nullptr;
  uint8_t _addr = 0x68;
  float _gxOff = 0, _gyOff = 0, _gzOff = 0;
};
