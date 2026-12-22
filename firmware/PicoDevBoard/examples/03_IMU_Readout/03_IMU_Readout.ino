// 03_IMU_Readout - read the on-board MPU-6050 (accelerometer, gyroscope, temperature)
//
// I2C: SDA = GPIO21, SCL = GPIO22, address 0x68. No extra library needed.
// Open the Serial Monitor (115200) or Serial Plotter to see the values.
// Keep the board still for the first 2 seconds: the gyro offset is measured then.

#include <PicoDevBoard.h>

PicoIMU imu;

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("03_IMU_Readout");

  if (!imu.begin()) {
    Serial.printf("MPU-6050 not found at 0x%02X (WHO_AM_I = 0x%02X). Check I2C.\n",
                  PICO_IMU_ADDR, imu.whoAmI());
    while (true) delay(1000);
  }
  Serial.println("MPU-6050 found. Keep the board still: calibrating gyro...");
  imu.calibrateGyro();
  Serial.println("ax_g ay_g az_g gx_dps gy_dps gz_dps temp_C roll_deg pitch_deg");
}

void loop() {
  PicoIMUData d;
  if (!imu.read(d)) {
    Serial.println("I2C read failed");
    delay(500);
    return;
  }
  Serial.printf("%.3f %.3f %.3f %.2f %.2f %.2f %.1f %.1f %.1f\n",
                d.ax, d.ay, d.az, d.gx, d.gy, d.gz, d.tempC,
                PicoIMU::roll(d), PicoIMU::pitch(d));
  delay(100);
}
