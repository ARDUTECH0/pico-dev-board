# Changelog

All notable changes to the PICO Dev Board hardware, firmware and documentation.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Hardware
- Prototype revision (unmarked on the PCB). Known issues are listed in the
  [README](README.md#known-issues-in-this-revision) and in detail in [docs/AUDIT.md](docs/AUDIT.md).
- Proposed fixes for the next revision are in the audit. No changes have been made to the design
  files yet.

### Firmware: PicoDevBoard library 0.1.0
- Board pin definitions and helpers (`PicoDevBoard.h`).
- Minimal MPU-6050 driver, no extra library needed.
- Examples: `01_RGB_LEDs`, `02_Boot_Button`, `03_IMU_Readout`, `04_Tilt_Color`, `05_WiFi_Scan`,
  `06_Web_Dashboard`, `07_Factory_Test`.
- All examples compile without warnings on ESP32 Arduino core 3.3.11.
- `07_Factory_Test` run on one prototype board: PASS.

### Documentation
- README, getting started (Windows, macOS, Linux), examples, hardware reference,
  troubleshooting and factory test procedure.
- Pinout card (SVG, PNG, A4 PDF) and a pin-by-pin check against the PCB netlist.
- 3D renders and feature graphics, generated from the design files.
- Hardware audit of the prototype revision.
