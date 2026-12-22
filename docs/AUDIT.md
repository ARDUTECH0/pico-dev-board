# PICO Dev Board (ESP32-PICO-D4): Hardware Audit

| | |
|---|---|
| Audit date | 2026-12-22 |
| Board revision | **TODO**: no revision marking exists on the PCB or in the files |
| Status | Review of the prototype revision. Fixes are proposed here; the design files have not been changed |
| Method | Review of the design files against manufacturer datasheets, plus tests on one prototype board (§2b). No electrical measurements (voltages, current, RF) have been made yet |

Status labels used in this document:

- **VERIFIED (files)**: read directly from the PCB/schematic files; reproducible with `tools/audit/`.
- **VERIFIED (datasheet)**: the requirement was read from the cited datasheet text.
- **NEEDS BOARD TEST**: the consequence can only be confirmed on a real board.
- **UNVERIFIED**: the source document could not be obtained; treat as a suspicion, not a fact.

---

## 0. Sources

| Source | Notes |
|---|---|
| PCB layout | EasyEDA export dated 2026-12-22 (`PCB_PCB_esp32pico_2026-12-22.json`). SHA-256 in `docs/audit/input_sha256.txt` |
| Schematic | EasyEDA project backup, 2023 (two sheets). Its netlist and all 31 parts match the 2026 PCB (`docs/audit/pcb_2023_vs_2026.txt`, `docs/audit/sch_2023_parts_flags.txt`) |
| Bill of materials | Reconstructed from the part attributes in the PCB file (Appendix A) |
| Datasheets | Listed in the references section below |

The design files are not yet published in this repository (TODO: `hardware/`).

### Board facts read from the PCB file (VERIFIED, files)

| Item | Value | Evidence |
|---|---|---|
| Outline | 53.0 mm × 26.0 mm | board-outline layer 10, `pcb_silk_and_board.txt` |
| Copper layers | 2 (top + bottom), GND pour on both | tracks on layers 1/2 only; two `COPPERAREA` on net GND |
| Mounting holes | 4 | `HOLE` records; hole size parameter = 1.5 mm. **TODO:** confirm in EasyEDA whether that is the radius or the diameter |
| Footprints | 31 (30 BOM parts + 1 PCB-trace antenna) | `pcb_summary.txt` |
| Board thickness, copper weight, finish | **TODO**: not stored in the file | |

---

## 1. Summary of findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| F1 | **Critical** | U3 value says **AMS1117-5**, but its BOM part is AMS1117-3.3 and its output feeds the 3.3 V rail | VERIFIED (files + LCSC) |
| F2 | **Critical** | CH340C runs at 5 V and drives ESP32 U0RXD with about 5 V logic (ESP32 max is 3.6 V) | VERIFIED (files + datasheets) |
| F3 | **Major** | USB-C CC pull-downs are 10 kΩ instead of 5.1 kΩ; many USB-C chargers may not turn on VBUS | VERIFIED (files); behaviour NEEDS BOARD TEST |
| F4 | **Major** | No bulk capacitor on 3.3 V (only 3 × 100 nF); AMS1117 needs 22 µF on its output for stability | VERIFIED (files + datasheet) |
| F5 | **Major** | GPIO16/GPIO17 (internal flash CS/data) are routed to header H2 | VERIFIED (files + datasheet) |
| F6 | **Major** | No I²C pull-up resistors on SDA/SCL | VERIFIED (files); MPU-6050 wording UNVERIFIED |
| F7 | **Major** | MPU-6050 CPOUT (charge pump) capacitor is 100 nF; 2.2 nF expected | Files VERIFIED; required value UNVERIFIED |
| F8 | **Major** | No antenna matching/tuning network between the PCB antenna and LNA_IN | VERIFIED (files + datasheet); RF NEEDS BOARD TEST |
| F9 | **Major** | H1 silkscreen: pin 15 marked "NC" but it is GND; pin 12 marked "VN" but it is GPIO37 | VERIFIED (files + datasheet) |
| F10 | **Major** | ESP32-PICO-D4 is NRND; MPU-6050 reported EOL | PICO: VERIFIED (datasheet); MPU: UNVERIFIED |
| F11 | Minor | EN reset capacitor is 100 nF (1 µF recommended) and sits 34 mm from the EN pin | VERIFIED |
| F12 | Minor | No local decoupling at CH340C VCC or at MPU-6050 VDD/VLOGIC; CH340C V3 has 10 µF instead of 0.1 µF | VERIFIED |
| F13 | Minor | VDD_SDIO (pin 26) left unconnected; guidelines recommend a 1 µF capacitor | Partly verified, TODO |
| F14 | Minor | No USB ESD protection, no VBUS fuse, header 5 V pin tied straight to VBUS, USB shell not connected | VERIFIED (files) |
| F15 | Minor | Strapping pins GPIO12/15/5 on headers with no marking | VERIFIED |
| F16 | Minor | Silkscreen/fab: all reference designators hidden; LEDs named "1".."4"; transistors "DTR1/RTS1"; no board name or revision; stray "vcc" text | VERIFIED (files) |
| F17 | Minor | GPIO4, MPU-6050 INT and LED4 DOUT are not broken out | VERIFIED (files) |
| F18 | Minor | 100 nF capacitors may be Y5V dielectric (+80/−20 %) | UNVERIFIED |
| F19 | Info | 3.3 V supply margin at low VBUS (AMS1117 dropout up to 1.3 V) | NEEDS BOARD TEST |
| F20 | Minor | Silk labels "A12"–"A35" clash with Arduino `Axx` macros (e.g. silk "A17" = GPIO17, but Arduino `A17` = GPIO27) | VERIFIED (files + ESP32 core) |

Section 3 lists what was checked and found **correct**.

---

## 2. Findings in detail

### F1: U3 is labeled AMS1117-5 but is used as the 3.3 V regulator (Critical)

**Evidence (VERIFIED, files)**
- PCB U3: value text `AMS1117-5`; BOM attributes `BOM_Manufacturer Part = AMS1117-3.3`, `BOM_Supplier Part = C6186` (`pcb_cpara.txt`). The 2023 schematic has the same mismatch (`sch_2023_parts_flags.txt`).
- Nets: U3.3 (VIN) = `+5V`; U3.2 and U3.4 (tab) = `3.3`, which feeds every ESP32 supply pin (U1.1, 3, 4, 19, 37, 43, 46) and the MPU-6050.
- LCSC C6186 product page title: "AMS1117-3.3 … Advanced Monolithic Systems".
- The AMS1117 pinout (fixed version: 1 Ground, 2 VOUT, 3 VIN, tab = output) matches the footprint wiring.

**Risk (VERIFIED, datasheet arithmetic)**: If someone builds the board from the visible value "AMS1117-5", the output is at least 5 V − 1.3 V (maximum dropout) = **≥ 3.7 V**. The ESP32-PICO absolute maximum on VDD pins is **3.6 V** (Table 16), so the chip could be damaged.

**Proposed fix**: Change U3's value/name to `AMS1117-3.3` in the schematic and PCB so the label, MPN and LCSC number agree.

### F2: CH340C powered from 5 V drives the ESP32 UART at 5 V levels (Critical)

**Evidence (VERIFIED, files)**
- U5.16 (VCC) = `+5V`. U5.4 (V3) goes only to C3 (10 µF), so it is not tied to VCC. That is the CH340 "5 V supply" configuration.
- U5.2 (TXD) → net `RX` → U1.40 (U0RXD / GPIO3) and header H1.8.
- U5.3 (RXD) → net `TX` → U1.41 (U0TXD / GPIO1) and header H1.9. The TX/RX crossover is correct.

**Requirement (VERIFIED, datasheets)**
- CH340 datasheet v2G, pin table: SOP-16 pin 2 = TXD, 3 = RXD, 4 = V3, 16 = VCC. Electrical table: **VOH ≥ VCC − 0.5 V**, so TXD high is ≥ 4.5 V at VCC = 5 V. RXD has an integrated pull-up to VCC.
- ESP32-PICO datasheet v1.5, Table 18: VIH max = **VDD + 0.3 V** (= 3.6 V at 3.3 V). Table 16: absolute maximum 3.6 V.
- CH340 v2G §power: for 3.3 V operation, "connects V3 with VCC", and connected circuits "cannot exceed 3.3V". CH340C supply range with V3 tied to VCC is 3.1–3.6 V.

**Risk**: GPIO3 is driven about 1 V above its maximum input voltage every time the PC sends data. The RXD pull-up also pulls the ESP32 TX pin and header pin H1.9 toward 5 V, and 5 V levels are exposed on the header pins labeled RX/TX. Long-term reliability is unknown. **NEEDS BOARD TEST** only for failure rate; the over-voltage itself is verified by the datasheets.

**Proposed fix (preferred)**: Supply CH340C from 3.3 V: connect U5.16 and U5.4 to the `3.3` net, replace C3 with 0.1 µF at U5.16, and budget up to 20 mA extra on the 3.3 V rail (CH340 ICC max). The DTR/RTS auto-reset transistors work the same at 3.3 V. **Alternative**: keep 5 V and add level shifting on TXD/RXD (more parts, not recommended).

### F3: USB-C CC pull-downs are 10 kΩ, not 5.1 kΩ (Major)

**Evidence (VERIFIED, files)**: R6 (10 kΩ) from USB1.A5 (CC1) to GND; R1 (10 kΩ) from USB1.B5 (CC2) to GND. Each CC pin has its own resistor, which is correct.

**Requirement (VERIFIED, secondary sources; spec table TODO)**
- A USB-C sink presents Rd = 5.1 kΩ on **each** CC pin (TI TPS25810 datasheet §7.1.3: "An UFP advertises Rd on both its CC pins"; applied-ee USB power notes).
- Source Rp current sources: 80 µA (Default), 180 µA (1.5 A), 330 µA (3.0 A) (TI TPS25810 datasheet §6.5, ISRC).
- For a 3 A source, "5V should only be applied when voltage vRd on CC is 0.85V < vRd < 2.45V" (Chromium USB-C cable and adapter notes, which cite Type-C spec Tables 4-23 to 4-25).

**Arithmetic**

| Source advertisement | Current | CC voltage with 10 kΩ | With 5.1 kΩ |
|---|---|---|---|
| Default USB | 80 µA | 0.80 V | 0.41 V |
| 1.5 A | 180 µA | 1.80 V | 0.92 V |
| 3.0 A | 330 µA | 3.30 V (above 2.45 V) | 1.68 V |

**Risk (NEEDS BOARD TEST)**: A 3 A USB-C source (many chargers and laptop ports) will probably see "no sink" and keep VBUS off, so the board will not power up with a C-to-C cable. USB-A-to-C cables have VBUS always on and will work, which can hide the problem during development. The 1.5 A source thresholds were not obtained (TODO: read the Type-C spec tables).

**Proposed fix**: R1 and R6 = 5.1 kΩ, 1 %. **Test**: power the board from (a) an A-to-C cable, (b) a C-to-C cable on a 3 A charger, and (c) a laptop USB-C port, and record whether VBUS appears.

### F4: No bulk capacitance on the 3.3 V rail (Major)

**Evidence (VERIFIED, files)**: The `3.3` net has only C1, C5, C7, all 100 nF (`pcb_nets.txt`). C1 is on the bottom, 6.4 mm from U3's output pin. The `+5V` input has only C8 and C9 (100 nF each). The 10 µF part on the board (C3) is on CH340 V3, not on 3.3 V.

**Requirement (VERIFIED, datasheets)**
- AMS1117 datasheet, "Stability": the output capacitor is part of the frequency compensation, and "The addition of 22µF solid tantalum on the output will ensure stability for all operating conditions."
- ESP32-PICO datasheet v1.5, Figure 10 (ESP32-PICO-D4 peripheral schematic): VDD33 has 10 µF + 0.1 µF.
- ESP Hardware Design Guidelines (ESP32 schematic checklist): at least 10 µF at the power entrance and 10 µF on the analog VDD3P3 rail.
- Wi-Fi TX peak current: up to 370 mA (802.11b, 19.5 dBm), Table 19.

**Risk (NEEDS BOARD TEST)**: LDO oscillation or ringing, and brown-out resets or Wi-Fi drop-outs during TX bursts.

**Proposed fix**: 22 µF (tantalum, per AMS1117) at U3 output; 10 µF + 0.1 µF next to U1 pins 3/4 (VDDA3P3); ≥ 10 µF at U3 input. Alternatively, choose an LDO specified as stable with ceramic output capacitors (**TODO**: select and verify the part).

### F5: GPIO16 and GPIO17 (in-package flash pins) are on header H2 (Major)

**Evidence (VERIFIED, files)**: H2.3 = net AT17 = U1.27 (IO17); H2.4 = net AT16 = U1.25 (IO16). Silkscreen shows "A17" and "A16" with no warning.

**Requirement (VERIFIED, datasheet)**: ESP32-PICO datasheet v1.5, Table 3: pin 25 IO16 = **FLASH_CS**; pin 27 IO17 = **SO/SIO1**. The datasheet says "It is not recommended to use the pins connected to flash/PSRAM for any other purposes." Table 7 marks both as "used for in-package flash".

**Risk**: Anything connected to these pins can corrupt flash access, causing crashes or a board that does not boot.

**Proposed fix**: Remove these two header connections. Re-use the positions for free pins that are not broken out today: **GPIO4** (U1.24, currently unconnected) and **GPIO9/GPIO10** (U1.28/U1.29; Table 7 says "can be used freely" on PICO-D4). For the current boards, mark H2.3/H2.4 "DO NOT USE" in all documentation.

### F6: No I²C pull-up resistors (Major)

**Evidence (VERIFIED, files)**: SCL = H1.7, U1.39 (GPIO22), U2.23. SDA = H1.10, U1.42 (GPIO21), U2.24. No resistor on either net.

**Requirement**: I²C is open-drain and needs pull-ups to VDD. The MPU-6050 datasheet statement could not be obtained (**UNVERIFIED**). The value of the ESP32 internal pull-ups was not checked (**TODO**).

**Risk (NEEDS BOARD TEST)**: The bus may work at 100 kHz with ESP32 internal pull-ups only, but rise times are not guaranteed. 400 kHz and external sensors on the header are at risk.

**Proposed fix**: 4.7 kΩ from SDA and SCL to 3.3 V (consider 2.2 kΩ if long external wires are expected). Firmware should not depend on the internal pull-ups.

### F7: MPU-6050 charge pump (CPOUT) capacitor is 100 nF (Major, value UNVERIFIED)

**Evidence (VERIFIED, files)**: C6 = 100 nF (0805F104Z500CT) between U2.20 (CPOUT) and GND. C2 = 100 nF on U2.10 (REGOUT).

**Requirement (UNVERIFIED)**: The MPU-6000/MPU-6050 Product Specification (PS-MPU-6000A-00 rev 3.4, §7.3 "Bill of Materials for External Components") could not be downloaded: TDK's server returned HTTP 503 and the mirrors were blocked. A third-party reference design (Flux) lists **2.2 nF** for CPOUT and 0.1 µF for REGOUT.

**Proposed fix**: Confirm against §7.3 of the official datasheet, then change C6 to the specified value (expected 2.2 nF, with the specified voltage rating). **Test**: check that the gyroscope works and that self-test passes on a real board.

### F8: No antenna matching or tuning network (Major)

**Evidence (VERIFIED, files)**
- Net `ANT` connects ANT2 (PCB-trace MIFA antenna, footprint from TI SWRA117D) directly to U1.2 (LNA_IN) with 0.3–0.5 mm track. There is no component or footprint in between.
- Both GND pours stop at x ≈ 4234.5 (file units). The antenna occupies x ≈ 4236–4251.5 at the right edge, so the copper keep-out under the antenna is correct.
- Two mounting holes, at (4242, 3229.6) and (4242, 3308.6), are about 3 mm beyond the ends of the antenna.

**Requirement (VERIFIED, datasheet)**: The ESP32-PICO integrates an "RF matching circuit". However, Figure 10 (the PICO-D4 peripheral schematic) still places a π network (L1, C3, C4 marked "TBD") between the antenna and LNA_IN. The ESP Hardware Design Guidelines recommend an antenna-side CLC network for tuning, which may be omitted only if the antenna is 50 Ω by simulation.

**Risk (NEEDS BOARD TEST)**: The antenna impedance on this board and stack-up is unknown. Range and certification results (radiated power, spurious emissions) cannot be predicted. Metal screws in the nearby holes may detune the antenna.

**Proposed fix**: Add a π footprint at the antenna feed: 0201 or 0402, series 0 Ω fitted, shunts not fitted. Tune with a VNA on real boards, and document the PCB stack-up (thickness and εr, **TODO**). Specify nylon hardware, or move the right-hand mounting holes. Run range and RF tests before claiming any wireless performance.

### F9: H1 silkscreen errors (Major)

**Evidence (VERIFIED, files)**: Each label was matched to the nearest pad; all labels sit about 1 mm left of their pin (`pcb_silk_and_board.txt`). Pin functions are from ESP32-PICO datasheet v1.5, Table 2.

| H1 pin | Silk label | Net → U1 pin | Actual function | Verdict |
|---|---|---|---|---|
| 11 | VP | U1.5 SENSOR_VP | GPIO36 (input only) | correct |
| 12 | **VN** | U1.6 SENSOR_CAPP | **GPIO37** (input only) | **wrong**: "VN" is GPIO39 |
| 13 | A38 | U1.7 SENSOR_CAPN | GPIO38 (input only) | correct |
| 14 | A39 | U1.8 SENSOR_VN | GPIO39 (input only) | correct |
| 15 | **NC** | GND | Ground | **wrong**: it is GND |

All other H1 labels and all 15 H2 labels match their nets.

**Proposed fix**: H1.12 → "37" and H1.15 → "GND". Consider using plain GPIO numbers everywhere ("36/37/38/39" instead of VP/VN) and dropping the "A" prefix, which reads as "analog". Add a marker for input-only pins.

### F10: Component lifecycle and replacement candidates (Major for a new product)

**ESP32-PICO-D4 (VERIFIED, datasheet)**: The ESP32-PICO Series Datasheet v1.5 marks ESP32-PICO-D4, -V3 and -V3-02 all as "Not Recommended for New Designs (NRND)". A board launched now would be built on a part that is being phased out.

**MPU-6050 (UNVERIFIED)**: The TDK product page returned HTTP 503 every time. A web-search summary reported that the page marks the MPU-6050 end-of-life and names the ICM-42670-P as its replacement. **TODO**: confirm on the TDK page before stating this publicly.

**Candidates to evaluate.** For every candidate, verify lifecycle, stock, footprint and Arduino support before choosing.

| Function | Candidate | Why consider it |
|---|---|---|
| MCU | ESP32-S3-PICO-1 (SiP) | Same SiP concept; native USB could remove the CH340C |
| MCU | Pre-certified Espressif module (e.g. ESP32-S3-MINI-1 or ESP32-C3-MINI-1) | Module radio certification may simplify FCC/CE work; the antenna design is done |
| IMU | TDK ICM-42670-P | Reported as TDK's replacement for MPU-6050 |
| IMU | ST LSM6DSO / LSM6DS3TR-C, Bosch BMI270 | Widely used 6-axis IMUs with Arduino libraries |

Any MCU change also changes the firmware, the pinout and all documentation.

### F11: EN (reset) RC network (Minor)

**Evidence (VERIFIED, files)**: R4 = 10 kΩ to 3.3 V, C4 = 100 nF to GND on EN. C4 is **34 mm** from U1.9 (EN) and R4 is 23 mm away; both sit near SW2.

**Requirement (VERIFIED, datasheet)**: ESP32-PICO datasheet v1.5 (note under the peripheral schematics): "R = 10 k and C = 1 µF" recommended for the EN RC delay.

**Proposed fix**: C4 = 1 µF placed next to U1.9. **Test (NEEDS BOARD TEST)**: repeated cold power-up with a slow-rising supply, and auto-reset/flash reliability.

### F12: Missing local decoupling (Minor)

**Evidence (VERIFIED, files)**
- CH340C VCC (U5.16): nearest `+5V` capacitor is C8, 15.3 mm away.
- CH340C V3 (U5.4): C3 = 10 µF.
- MPU-6050: nearest `3.3` capacitor is C5, 13.7 mm from VDD (U2.13) and 11.3 mm from VLOGIC (U2.8).

**Requirement**: CH340 v2G says VCC "requires an external 0.1uF decoupling capacitor", and V3 takes 0.1 µF when VCC is 5 V (VERIFIED). MPU-6050 VDD/VLOGIC bypass values are in §7.3 of its datasheet (**UNVERIFIED**, not obtained).

**Proposed fix**: 0.1 µF directly at U5.16. If F2 is applied (3.3 V operation), V3 ties to VCC and C3 is removed. Add bypass capacitors at U2.13 and U2.8 per MPU-6050 §7.3.

### F13: VDD_SDIO pin left unconnected (Minor, TODO)

**Evidence (VERIFIED, files)**: U1.26 (VDD_SDIO) has no net.

**Requirement**: The ESP Hardware Design Guidelines recommend "a 1 μF filter capacitor close to the VDD_SDIO pin" in 3.3 V mode. The PICO-D4 datasheet's Figure 10 appears to show a capacitor at VDD_SDIO, but the extracted text of the figure is scrambled (**TODO**: check the figure visually). The SiP integrates its own filter capacitors, so the external capacitor may be optional.

**Proposed fix**: Add a 1 µF footprint at U1.26 and fit it unless Espressif guidance says otherwise.

### F14: USB power-path protection (Minor)

**Evidence (VERIFIED, files)**
- There is no ESD device on D+/D−/CC/VBUS.
- There is no fuse.
- `+5V` = USB VBUS is wired directly to header H2.2 ("5V") and to the LEDs.
- USB1 shell/mounting pads 1–4 have no net.

**Risk**: If an external 5 V supply is connected to H2.2 while USB is plugged in, current flows back into the PC's USB port. There is no protection against static discharge at the connector.

**Proposed fix**: USB ESD array (e.g. a USBLC6-2 class device; **TODO**: select a part); a Schottky or ideal-diode from VBUS to +5V; a resettable fuse on VBUS; connect the shell to GND (directly or through an RC; **TODO**: decide).

### F15: Strapping pins on the headers (Minor)

**Evidence (VERIFIED, files + datasheet)**: GPIO12/MTDI = H2.7, GPIO15/MTDO = H2.5, GPIO5 = H1.3, GPIO2 = WS2812 data, GPIO0 = BOOT button with R5 10 kΩ pull-up.

- ESP32-PICO datasheet §3.2: MTDI = 1 at reset selects the 1.8 V VDD_SDIO supply. The embedded flash is 3.3 V (Figure 10 label "Flash(3.3V)"), and the datasheet notes "MTDI/IO12 should hold bit "0" during module power-on reset."
- GPIO2 drives WS2812B DIN. The WS2812B-2020 input current is ±1 µA max, so it should not disturb the strapping value (**NEEDS BOARD TEST**: download mode with LEDs fitted).

**Proposed fix**: Mark strapping pins on the silkscreen and in the pinout, and warn in the docs that anything pulling GPIO12 high at power-up will stop the board from booting.

### F16: Silkscreen and fabrication markings (Minor)

**Evidence (VERIFIED, files)**
- Every component designator has `display=none`, so no reference designators are printed.
- The LEDs are named `1`, `2`, `3`, `4` (no prefix). The transistors are named `DTR1`/`RTS1` (the usual prefix is Q).
- Bottom silkscreen has a stray text "vcc" 4.5 mm from H2.1, which is a GND pin.
- The only identity text is "SeifEmad". There is no board name, revision or date.

**Proposed fix**: Rename to LED1–LED4 and Q1/Q2. Show designators, or ship an assembly drawing. Remove "vcc". Add "PICO Dev Board rev X.Y" and the date.

### F17: Functions that are not broken out (Minor)

**Evidence (VERIFIED, files)**: GPIO4 (U1.24) is connected to nothing. The MPU-6050 INT pin (U2.12) is unconnected, so there is no motion interrupt or wake-up. LED4 DOUT (net `4_1`) is unconnected, so the LED chain cannot be extended.

**Proposed fix**: Route MPU INT to a free GPIO (e.g. GPIO4, or an RTC-capable pin if wake-on-motion is wanted). Bring LED4 DOUT to a pad or header pin.

### F18: Dielectric of the 100 nF capacitors (Minor, UNVERIFIED)

**Evidence**: All 100 nF parts are Walsin `0805F104Z500CT` (LCSC C575472). The "F…Z" code may indicate Y5V dielectric with +80/−20 % tolerance. **TODO**: confirm on the LCSC/Walsin datasheet.

**Proposed fix**: If confirmed, switch to X7R or X5R.

### F19: 3.3 V margin at low VBUS (Info, NEEDS BOARD TEST)

**Evidence**: The AMS1117-3.3 regulation spec is for VIN ≥ 4.75 V, with dropout up to 1.3 V at 800 mA (AMS1117 datasheet). The ESP32-PICO operating range is 3.0–3.6 V (datasheet v1.5). VBUS at the board may sag below 4.75 V with long cables or weak ports.

**Load estimate** (from datasheet maxima, not measured):
- ESP32 Wi-Fi TX peak: 370 mA.
- CH340: 20 mA max.
- LEDs: 4 × 3 channels × 12 mA = 144 mA, on +5V and not through the LDO.
- MPU-6050: **TODO**.
- LDO dissipation at peak: about (5 − 3.3) V × 0.39 A ≈ 0.66 W. Thermal behaviour: **TODO**, measure.

**Test**: Measure the 3.3 V rail with an oscilloscope during Wi-Fi TX at VBUS = 5.0 V and 4.5 V, and measure U3 temperature.

### F20: "A" prefix on silk labels clashes with Arduino analog-pin macros (Minor)

**Evidence (VERIFIED)**: Header silk uses "A5", "A12" … "A35" to mean GPIO numbers. The ESP32 Arduino core (3.3.11, `variants/pico32/pins_arduino.h`) defines a different set of `Axx` constants, so the same text names a different pin in code:

| Silk label (meaning) | Arduino macro with the same name | Result |
|---|---|---|
| "A12" (GPIO12) | `A12 = 2` | GPIO2 instead of GPIO12 |
| "A13" (GPIO13) | `A13 = 15` | GPIO15 instead of GPIO13 |
| "A14" (GPIO14) | `A14 = 13` | GPIO13 instead of GPIO14 |
| "A15" (GPIO15) | `A15 = 12` | GPIO12 instead of GPIO15 |
| "A16" (GPIO16) | `A16 = 14` | GPIO14 instead of GPIO16 |
| "A17" (GPIO17) | `A17 = 27` | GPIO27 instead of GPIO17 |

**Proposed fix**: Print plain GPIO numbers ("12", "IO12" or "GPIO12") on the silkscreen. Until then, every document must say: use the number, not `Axx`.

---

## 2b. Verified on the real board (2026-12-22, one board, MAC d4:d4:da:83:58:44)

Read with esptool v5.3.1 over the on-board CH340C (COM7). These are observations on **one** board, not production statistics.

| Item | Result |
|---|---|
| USB enumeration | Windows shows "USB-SERIAL CH340", VID 1A86 / PID 7523 |
| Chip | ESP32-PICO-D4, revision v1.0, 40 MHz crystal (esptool `chip-id`) |
| Flash | 4 MB, JEDEC manufacturer 0xC8, device 0x4016 (esptool `flash-id`) |
| Auto-reset (RTS → EN) | Works: the ROM boot log appears after an RTS pulse |
| Auto-program (DTR/RTS → IO0/EN) | Works: esptool entered download mode with no button pressed |
| Original firmware | Erased at the owner's request; no backup was kept |
| Factory test 0.1.0, auto mode (2026-12-22T05:55:38Z) | **RESULT PASS**. Log: `docs/factory-test/results/2026-12-22_board_d4d4da835844.csv` |
| I²C with internal pull-ups only, 100 kHz | MPU-6050 found at 0x68, WHO_AM_I = 0x68, 100 consecutive reads OK (F6: works on this board at 100 kHz; not a guarantee) |
| MPU-6050 accelerometer, board at rest | \|a\| = 1.054 g |
| MPU-6050 gyroscope with C6 = 100 nF on CPOUT | Running (values change); mean offset at rest 1.39 °/s. F7 is not shown to break the gyro on this board, but the capacitor value is still to be checked against the datasheet |
| MPU-6050 die temperature | 26.1 °C |
| Wi-Fi scan (PCB antenna, no tuning network) | 8 networks visible, best RSSI −53 dBm at the test location. This is not a range or antenna-efficiency measurement (F8 still open) |
| WS2812B-2020 LEDs (interactive run, 2026-12-22T06:00Z) | **PASS by owner observation**: all 4 LEDs showed red, green, blue and white in turn. This confirms GPIO2 at 3.3 V drives the 5 V LED chain on this board |
| BOOT button (same run) | **PASS, measured by firmware**: press and release on GPIO0 detected |

---

## 3. Checked and found correct (VERIFIED)

- **ESP32-PICO-D4 pin assignment**: all U1 nets match the datasheet v1.5 pin table. Supply pins 1, 3, 4, 19, 37, 43, 46 → 3.3 V; pad 49 → GND; NC pins 44/45/47/48 are left open, as the datasheet says.
- **UART crossover**: CH340C TXD (pin 2) → ESP32 U0RXD (pin 40); CH340C RXD (pin 3) ← ESP32 U0TXD (pin 41). Only the voltage is wrong (F2).
- **Auto-reset/boot circuit**: DTR1 has its base fed from DTR# through R3, emitter on RTS#, collector on EN. RTS1 has its base fed from RTS# through R2, emitter on DTR#, collector on IO0. This is the common two-transistor arrangement. NEEDS BOARD TEST: upload without pressing buttons.
- **USB data**: A6/B6 → D+ and A7/B7 → D− (both plug orientations) go to CH340C UD+ (pin 5) and UD− (pin 6), which the datasheet says connect directly. CH340C needs no crystal (v2G: "integrated 12MHz clock"). Pin 7 NC is left open ("must be suspended").
- **AMS1117 footprint pinout** matches the datasheet (only the value label is wrong, F1).
- **WS2812B-2020**: pinout 1 DO, 2 GND, 3 DI, 4 VDD matches. The chain LED1 → LED2 → LED3 → LED4 is correct. VIH min is 2.7 V at VDD = 5 V, so 3.3 V data from GPIO2 is within spec, and the datasheet says no external capacitors are required.
- **Buttons**: SW1 shorts IO0 (BOOT) to GND; SW2 shorts EN to GND. The silk labels "BOOT" and "EN" are next to the right buttons.
- **CC resistors**: CC1 and CC2 each have their own resistor (only the value is wrong, F3).
- **Antenna keep-out**: no GND pour under the antenna on either layer.
- **MPU-6050 wiring**: AD0, CLKIN and FSYNC are tied to GND; SCL/SDA go to GPIO22/GPIO21. Whether this is correct per the datasheet is UNVERIFIED (datasheet not obtained); the I²C address that results from AD0 = GND is TODO.
- **Header H2 labels and the other H1 labels** match their nets.

---

## 4. Needs testing on the real board

None of these have been done, and no results exist.

| # | Test | Related finding |
|---|---|---|
| T1 | Power-up from A-to-C cable, C-to-C cable on a 3 A charger, laptop USB-C port | F3 |
| T2 | 3.3 V rail ripple and droop during Wi-Fi TX; LDO stability (oscilloscope) | F4, F19 |
| T3 | UART RX line voltage (expect about 5 V on GPIO3 with the current design) | F2 |
| T4 | Auto-program via DTR/RTS (**done on 1 board, works**, see §2b); manual BOOT + EN download mode (not yet tested) | §3 |
| T5 | I²C bus rise time (oscilloscope, not done); MPU-6050 WHO_AM_I (**done on 1 board, OK**); self-test (not done) | F6, F7 |
| T6 | Gyroscope operation with C6 = 100 nF (**done on 1 board: running, offset 1.39 °/s**); self-test (not done) | F7 |
| T7 | Wi-Fi RSSI and range vs. a reference board; antenna S11 with a VNA | F8 |
| T8 | Boot with external loads on GPIO12/15/5; boot with LEDs fitted (GPIO2) | F15 |
| T9 | Current consumption (idle, Wi-Fi TX, LEDs full white) and U3 temperature | F19 |
| T10 | Cold-start reliability (×100 power cycles) | F11 |

---

## 5. Proposed changes for the next revision (summary)

These are proposals only; no hardware file was modified.

| Change | Fixes |
|---|---|
| U3 value → AMS1117-3.3 | F1 |
| CH340C VCC and V3 → 3.3 V; 0.1 µF at VCC; remove C3 | F2, F12 |
| R1, R6 → 5.1 kΩ 1 % | F3 |
| Add 22 µF at LDO output, 10 µF + 0.1 µF at VDDA3P3, ≥ 10 µF at LDO input | F4 |
| Disconnect GPIO16/17 from H2; route GPIO4/GPIO9/GPIO10 instead | F5, F17 |
| Add 4.7 kΩ pull-ups on SDA/SCL | F6 |
| C6 → value from MPU-6050 datasheet §7.3 (expected 2.2 nF); local bypass at U2 | F7, F12 |
| Add π-network footprint at antenna feed; review mounting holes near antenna | F8 |
| Fix H1.12 → "37", H1.15 → "GND"; mark input-only and strapping pins | F9, F15 |
| Evaluate replacement MCU/IMU before production | F10 |
| C4 → 1 µF, placed at EN pin | F11 |
| 1 µF footprint on VDD_SDIO | F13 |
| USB ESD, VBUS fuse, reverse-current diode to header 5 V, shell to GND | F14 |
| Route MPU INT and LED4 DOUT | F17 |
| Designators, LED/Q prefixes, board name + revision on silk, remove "vcc" | F16 |
| Confirm 100 nF dielectric; use X7R/X5R | F18 |

---

## 6. Sources

| Document | Version | Used for |
|---|---|---|
| Espressif *ESP32-PICO Series Datasheet* (documentation.espressif.com/esp32-pico-d4_datasheet_en.pdf) | v1.5 | Pin table (Tab. 2), flash pins (Tab. 3, Tab. 7), VDD_SDIO (§3.2), absolute max (Tab. 16), DC characteristics (Tab. 18), Wi-Fi current (Tab. 19), peripheral schematic (Fig. 10), EN RC note, NRND status |
| Espressif *ESP Hardware Design Guidelines*, ESP32 Schematic Checklist (docs.espressif.com) | online, retrieved 2026-12-22 | Decoupling, VDD_SDIO capacitor, RF CLC, EN RC, strapping |
| WCH *CH340 Datasheet* (mirror: mikrocontroller.net/attachment/528524/CH340DS1.PDF) | v2G | Pinout, V3/VCC rules, VOH, supply ranges, integrated clock |
| Advanced Monolithic Systems *AMS1117* datasheet (mirror: files.waveshare.com/upload/b/b8/AMS1117-datasheet.pdf) | n/a | Pinout, 22 µF stability, dropout, regulation range |
| LCSC product page C6186 | retrieved 2026-12-22 | C6186 = AMS1117-3.3 |
| Worldsemi *WS2812B-2020* datasheet (cdn-shop.adafruit.com/product-files/4684/…V1.3_EN.pdf) | V1.3 | Pinout, VIH, supply, no external caps |
| TI *TPS25810* datasheet (ti.com/document-viewer/TPS25810) | online | Rp current sources 80/180/330 µA; UFP Rd on both CC pins |
| Chromium OS *USB Type-C Cable and Adapter Tips and Tricks* | online | 3 A source vRd window 0.85–2.45 V |
| applied-ee *USB Power Fundamentals* | online (summary-level read) | Rd = 5.1 kΩ |
| TDK *MPU-6000/MPU-6050 Product Specification* PS-MPU-6000A-00 | rev 3.4 | **Not obtained**: F6, F7, F10 and F12 MPU items remain UNVERIFIED |
| USB-IF *USB Type-C Cable and Connector Specification* | Release 2.5 | **Not read**: exact vRd/vOPEN tables are TODO |

### Reproducing the evidence

```powershell
py -3 -I tools\audit\parse_pcb.py path\to\PCB_PCB_esp32pico_2026-12-22.json nets
```

Modes: `summary`, `pads`, `nets`, `text`, `tracks`, `cpara`. Also `tools\audit\silk_map.py` (silk label → pin mapping, outline, holes, pours), `tools\audit\caps.py` (capacitor placement) and `tools\audit\sch.py` (schematic parts and net flags). Saved outputs are in `docs/audit/`.

---

## Appendix A: BOM reconstructed from PCB attributes

No BOM file was supplied. This table is generated from the part attributes in the PCB file, so it shows what the design *specifies*, not what was purchased.

| Qty | Designators | Value | MPN | Manufacturer | LCSC | Package |
|---|---|---|---|---|---|---|
| 1 | U1 | ESP32-PICO-D4 | ESP32-PICO-D4 | Espressif | C193707 | LGA-48 7×7 |
| 1 | U2 | MPU-6050 | MPU-6050 | TDK InvenSense | C24112 | QFN-24 4×4 |
| 1 | U3 | **AMS1117-5 (label) / AMS1117-3.3 (MPN)**, see F1 | AMS1117-3.3 | AMS | C6186 | SOT-223 |
| 1 | U5 | CH340C | CH340C | WCH | C84681 | SOP-16 |
| 1 | USB1 | USB-C 16P | KH-TYPE-C-16P | Kinghelm | C709357 | SMD |
| 4 | 1, 2, 3, 4 | WS2812B-2020 | WS2812B-2020 | Worldsemi | C965555 | 2.0×2.0 mm |
| 2 | DTR1, RTS1 | NPN | MMBT2222A-G | CJ | C164898 | SOT-23 |
| 2 | SW1, SW2 | Tactile switch | SKPMBHE010 | ALPS | C115350 | 6×6 SMD |
| 2 | H1, H2 | 1×15 header 2.54 mm | KH-2.54PH180-1X15P-L11.5 | Kinghelm | C2932704 | THT |
| 8 | C1, C2, C4, C5, C6, C7, C8, C9 | 100 nF | 0805F104Z500CT | Walsin | C575472 | 0805 |
| 1 | C3 | 10 µF | C2012X7R1A106KT0A0E | TDK | C342745 | 0805 |
| 4 | R1, R4, R5, R6 | 10 kΩ | RNCS0805BKE10K0 | Stackpole | C346681 | 0805 |
| 2 | R2, R3 | 10 kΩ | QR0805J10KP05 | EVER OHMS | C149881 | 0805 |
| — | ANT2 | PCB MIFA antenna (copper) | — | — | — | — |

TODO: unit prices, stock and alternates; matching to the real purchased BOM once `hardware/` is supplied.
