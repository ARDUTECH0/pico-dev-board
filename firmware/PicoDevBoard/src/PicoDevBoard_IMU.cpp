#include "PicoDevBoard.h"

static constexpr float ACCEL_LSB_PER_G   = 16384.0f;  // +-2 g
static constexpr float GYRO_LSB_PER_DPS  = 131.0f;    // +-250 dps

bool PicoIMU::begin(TwoWire &wire, uint8_t address) {
  _wire = &wire;
  _addr = address;
  _wire->begin(PICO_SDA_PIN, PICO_SCL_PIN, PICO_I2C_HZ);

  if (whoAmI() != WHO_AM_I_VALUE) return false;

  // Device reset (PWR_MGMT_1 bit 7), then wait for the bit to clear.
  writeReg(REG_PWR_MGMT_1, 0x80);
  uint32_t t0 = millis();
  uint8_t v = 0x80;
  while ((v & 0x80) && millis() - t0 < 200) {
    delay(5);
    if (!readRegs(REG_PWR_MGMT_1, &v, 1)) v = 0x80;
  }
  delay(10);

  // Wake up, clock = internal 8 MHz oscillator (CLKSEL = 0). The gyro PLL (CLKSEL = 1)
  // is often recommended, but the internal oscillator keeps the accelerometer usable
  // even if the gyro does not start (see audit F7, CPOUT capacitor).
  if (!writeReg(REG_PWR_MGMT_1, 0x00)) return false;
  writeReg(REG_CONFIG, 0x03);        // DLPF ~44 Hz
  writeReg(REG_SMPLRT_DIV, 9);       // 1 kHz / (1 + 9) = 100 Hz
  writeReg(REG_GYRO_CONFIG, 0x00);   // +-250 dps
  writeReg(REG_ACCEL_CONFIG, 0x00);  // +-2 g
  delay(50);
  return true;
}

uint8_t PicoIMU::whoAmI() {
  uint8_t id = 0;
  if (!readRegs(REG_WHO_AM_I, &id, 1)) return 0;
  return id;
}

bool PicoIMU::read(PicoIMUData &out) {
  uint8_t b[14];
  if (!readRegs(REG_ACCEL_XOUT_H, b, sizeof(b))) return false;
  auto s16 = [&](int i) { return (int16_t)((b[i] << 8) | b[i + 1]); };
  out.ax = s16(0) / ACCEL_LSB_PER_G;
  out.ay = s16(2) / ACCEL_LSB_PER_G;
  out.az = s16(4) / ACCEL_LSB_PER_G;
  out.tempC = s16(6) / 340.0f + 36.53f;
  out.gx = s16(8) / GYRO_LSB_PER_DPS - _gxOff;
  out.gy = s16(10) / GYRO_LSB_PER_DPS - _gyOff;
  out.gz = s16(12) / GYRO_LSB_PER_DPS - _gzOff;
  return true;
}

bool PicoIMU::calibrateGyro(uint16_t samples) {
  _gxOff = _gyOff = _gzOff = 0;
  double sx = 0, sy = 0, sz = 0;
  PicoIMUData d;
  for (uint16_t i = 0; i < samples; i++) {
    if (!read(d)) return false;
    sx += d.gx; sy += d.gy; sz += d.gz;
    delay(5);
  }
  _gxOff = sx / samples; _gyOff = sy / samples; _gzOff = sz / samples;
  return true;
}

float PicoIMU::roll(const PicoIMUData &d) {
  return atan2f(d.ay, d.az) * 180.0f / PI;
}

float PicoIMU::pitch(const PicoIMUData &d) {
  return atan2f(-d.ax, sqrtf(d.ay * d.ay + d.az * d.az)) * 180.0f / PI;
}

bool PicoIMU::writeReg(uint8_t reg, uint8_t value) {
  _wire->beginTransmission(_addr);
  _wire->write(reg);
  _wire->write(value);
  return _wire->endTransmission() == 0;
}

bool PicoIMU::readRegs(uint8_t reg, uint8_t *buf, size_t len) {
  _wire->beginTransmission(_addr);
  _wire->write(reg);
  if (_wire->endTransmission(false) != 0) return false;
  if (_wire->requestFrom(_addr, (uint8_t)len) != len) return false;
  for (size_t i = 0; i < len; i++) buf[i] = _wire->read();
  return true;
}
