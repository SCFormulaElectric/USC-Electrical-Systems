# Motherboard 2027 · VCU integration

[Top level](motherboard-interconnect.png) · [VCU drawing](vcu.png) · [Debug LEDs and GPIO assignments](debug-leds.md) · [BSPD current sensor](bspd-lem.md) · [Roll Hoop Light Control](roll-hoop.png) · [Cooling Control](cooling-control.png) · [100-pin comparison with DDAQ](vcu-ddaq-mcu-pins.csv) · [Relay and reset notes](relay-audit.md)

## BSPD bring-up and supply measurements

U201 pins 43 and 45 are PE12 (hard braking) and PE14 (high current). Configure both as digital inputs without pulls. PE13 on pin 44 still drives BUZZER_EN. Remove the zero-ohm links R282 and R285 after bring-up and ignore both readings in service. J208 is a test socket for GND, +3.3 V, VCU +5 V and V7 on pins 1 through 4 respectively. See the [integration record](layout/integration.md).

## Sheet connections

The VCU on sheet 4 supplies three lamp commands and BUZZER_EN to sheet 6 and PUMP_DRIVE and REF_5V to sheet 7. The filtered ADC_AIN6 and ADC_AIN7 signals return to U505 on sheet 4. J301 pin 52 now carries the switched return for both buzzers.

## Vehicle harness

| ADS8688 | Connector pin | Measurement | Connection |
|---|---|---|---|
| 0 | J301.3 | Brake 1 | BSPD BRAKE_RAW |
| 1 | J301.6 | Brake 2 | |
| 2 | J301.9 | Pedal 1 | Supply 7, return 8 |
| 3 | J301.12 | Pedal 2 | Supply 10, return 11 |
| 4 | J301.62 | AUX_AN1 | Auxiliary analog input |
| 5 | J304.2 | LEM_CH2 | External LEM, telemetry only |
| 6 | J301.27 | Temp_Sense_1 | Return 28 to GND |
| 7 | J301.29 | Temp_Sense_2 | Return 30 to GND |

Channels 0–4 retain the DDAQ 100 kΩ input pull-down, 1 kΩ series resistor, 100 nF capacitor and paired PSM712 clamps. The two spare digital optocouplers and separate analog divider were omitted. Set [ADS8688](https://www.ti.com/lit/ds/symlink/ads8688.pdf) ranges and calibration from the actual sensor specifications. Check loading and filtering on pin 3 against BSPD trip levels, timing and open-wire behavior. Disconnect the former accumulator CH1 lead at J301.62 (DRC26-40SA cavity 38) before connecting an auxiliary voltage signal. AIN4 uses R569, R577, C577 and D513. No pull-up is fitted. J301.33 is now NC. Leave that cavity open.

J304.1 goes to the BSPD only. J304.2 feeds U505 pin 27 through R570 (13 kΩ). C17 and C578 are 10 nF each. R578 provides 100 kΩ bias, D513 protects the ADC input and R592 matches the return impedance at U505 pin 26. Configure AIN5 for 0–5.12 V with the 4.096 V reference. Calibrate zero and gain with the assembled front end. See the [LEM measurement and fault checks](bspd-lem.md).

### Coolant temperature

[Cooling Control, sheet 7](cooling-control.png) uses two external [GE-1935 thermistors](https://amphenol-sensors.com/hubfs/Documents/AAS-920-657F-Thermometrics-GE1935-103020-web.pdf). Run each sensor as a signal and return pair. J301 pins 28 and 30 connect to board ground. Use the J301 pin numbers above when checking the harness, which lists a different pin assignment in the 2027 spreadsheet.

R579 and R580 pull each signal up to REF_5V through 10 kΩ (0.1%). R571 and R572 feed U505 pins 12 and 14 through 1 kΩ. C579 and C580 provide 100 nF to ground and D514 protects both inputs. Configure both channels for 0–5.12 V in firmware. Expect approximately 2.5 V at 25 °C, falling as the coolant warms. Verify open and short detection on the bench.

## Water pump PWM

[The pump driver on sheet 7](water-pump.png) connects [U201 PD12, pin 59, AF2 TIM4_CH1](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf#page=76) to the gate of Q257 through R272. The open-drain output reaches J301 pin 32 through F202. Pin 31 stays reserved for the fan.

The design assumes a [Pierburg CWA150, 7.09578.00.0](https://tecomotive.com/download/datasheets/CWA150_EN.pdf). The [team cooling notes](https://docs.google.com/document/d/14Y1PNu4MC4wJy1WB-prKor_RZ-DdkdGasuos_e0BNe8) leave the installed part number open. Confirm the part, pin orientation, internal pull-up and duty map before connecting it. Wire pump pin 2 to J301.32, pin 1 to GLV ground through a dedicated power return and pin 3 to separately fused, steady 12 V. Size that branch for the actual pump and harness. Keep motor current out of J301.32 and the sensor returns.

- **Electrical levels.** R272 (1 kΩ) and R273 (10 kΩ) give the [AO3400A](https://www.aosmd.com/res/datasheets/AO3400A.pdf) about 3.0 V gate drive from 3.3 V. The pump provides the 2 kΩ pull-up. At 16 V the nominal sink current is about 8 mA. No VCU pull-up is fitted.
- **Firmware.** Start with 100 Hz and a push-pull timer output. Q257 inverts the signal. For 75% high time at the pump, set PD12 high for 25% of each period. The [CWA150 command table](https://www.t7design.co.uk/pierburg-cwa150-brushless-water-pump-20mm-od-12v-cwa150.html) lists 10% at the pump for stop and 15–95% for speed control. Both extremes command emergency running. On MCU reset, R273 turns Q257 off and the pump pulls the line high. Expect full speed with pump power present. Isolate power before service.
- **Protection and layout.** Place [D257](https://www.bourns.com/docs/Product-Datasheets/SMAJ-Q.pdf) at J301, cathode to pin 32, with a short ground path. [F202](https://www.littelfuse.com/assetdocs/resettable-ptcs-1206l-datasheet?assetguid=2b6a1515-d4ee-4c83-8bd4-152b4901b8f5) is a 50 mA hold resettable fuse on the signal only. Verify fault current and trip time. Check Q257 drain peaks against 30 V for the expected harness transients. The TVS specifies 26 V at 15.4 A for 10/1000 µs and 33.8 V at 77 A for 8/20 µs. Revisit the clamp or use a higher-voltage MOSFET if required by surge testing.
- **Bench test.** With traction power isolated, use a 2 kΩ pull-up to a current-limited 12 V supply in place of the pump. Scope J301.32 at reset and at several duty cycles. Confirm the line rises to the external supply, falls close to ground and has the intended high time. Test the actual pump only in a filled, primed loop. Verify flow on reset, loss of control and override.

## CAN shield connections

On sheet 1, R301 bonds J301 pins 17, 38, 47 and 57 (CAN1_SH) to board GND. R302 bonds J301 pin 24 (CAN2_SH) to board GND. Fit both 0 Ω links. Place them close to J301 with short ground paths. Check for existing shield bonds in the harness and connected equipment before relying on single-point grounding.

## Roll hoop lights and buzzers

[Roll Hoop Light Control, sheet 6](roll-hoop.png) · [Reference logic](roll_hoop.h) · [Host test](roll_hoop_test.c)

**Harness change.** Move J301.52 from the old ground circuit to J2.7 (Speaker_Out) on the 2027 roll hoop board. Keep it isolated from permanent ground and disconnect any previous speaker driver. Disconnect both former auxiliary sensors before fitting this revision. J301 pins 63 and 64 now sink lamp current. The separate EXC_MON input is unchanged.

| Function | U201 pin | GPIO net | Switch | J301 | Rollhoop_2027 destination |
|---|---|---|---|---|---|
| Red TSSI | PE9 / 40 | TSSI_RED_EN | Q254 | 63 | J2.5 → J4.3 and J5.3 |
| Green TSSI | PE10 / 41 | TSSI_GREEN_EN | Q255 | 64 | J2.8 → J4.2 and J5.2 |
| Amber RML lamp check | PE11 / 42 | RML_CHECK | Q256 | 40 and 50 | J1.1 → J4.4 and J5.4 |
| Both piezo buzzers | PE13 / 44 | BUZZER_EN | Q258 | 52 | J2.7 → Speaker1.2 and Speaker2.2 |

Run three dedicated returns to J2 on the passive [2027 roll hoop board](../../../Rollhoop_2027/Roll_Hoop_Board.kicad_sch). Disconnect any former dashboard drivers. Do not use the pinout of the separate MCU-based Rollhoop Board. The hardwired RML controller's LED_RETURN at J301.40 remains connected directly to J301.50. Q256 only adds a parallel path to GLV ground during the startup check. A stuck-high PE11 or a shorted return can mask the normal flash.

The nominal 12 V feed is J301.51 through F407. Provide a separate GLV ground path for the panel and dashboard ground net through J1.11 or J2.6. Verify that path with Q258 off. Verify the harness against the assembled board. Its PCB puts J1.5 on +12V with lamp pins 5 and 6 and Speaker1.1 and Speaker2.1, but its schematic separates RLH_PWR from +12V. The PCB names the lamp headers Front_Panel1 and Back_Panel1. J2 pins 2 and 12 also swap CAN_H and CAN_S between the schematic and PCB. The lamp return contacts agree. Check continuity unpowered before applying power. Keep both light assemblies current-limited. **F407 is provisionally 3 A.** Check simultaneous loads, inrush, conductor ratings and fault clearing.

Each [AO3400A](https://www.aosmd.com/res/datasheets/AO3400A.pdf) has a 1 kΩ gate resistor and 10 kΩ gate-to-source pull-down. A 3.3 V high gives about 3.0 V at the gate. LOW or high impedance releases the return. Put each [SMAJ15CA](https://www.lcsc.com/product-detail/C499741.html) near the harness entry with a short GLV return. Verify the actual off-state voltage against the 15 V standoff, the clamped waveform against the 30 V MOSFET limit, and combined load current and heating. The switches have no active current limit.

### Buzzer wiring and control

Q258 switches both buzzer negatives together. The design assumes 12 V active piezo buzzers with internal oscillators. Check the actual part number, voltage range, polarity, inrush and total current before powering the pair. [External-drive piezo elements](https://www.murata.com/en-eu/products/sound/library/basic/circuit) need a suitable waveform and discharge path. A steady on command alone will not sustain a tone on a bare element.

Set [U201 PE13](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf#page=62) low before enabling push-pull output. Keep it low on USB power alone and during lamp check. Drive it high to sound both buzzers. The lamp helper only controls PE9–PE11. R274 is the 1 kΩ gate resistor, R275 is the 10 kΩ pull-down and D258 protects the switched return.

With power off, confirm continuity from J301.52 to both buzzer negatives and check for an unintended connection to GLV ground. Verify the positive supply to both buzzers separately. With traction power isolated, test with a fused, current-limited supply. Confirm silence on reset and during lamp check, then verify the pair switches together with PE13 and the lights remain independent.

### Lamp control and test

Use the [2027 rules](https://www.fsaeonline.com/cdsweb/gen/DownloadDocument.aspx?DocumentID=da79bcb4-0935-4f7b-83d7-0dbb8ce68d38), EV.6.1.7, EV.6.2.6–7 and EV.6.3. Initialize PE9–PE11 low before enabling push-pull outputs. Keep them low on USB alone. On the first GLV-on sample, supply the shared lamp-check event to roll_hoop_tick. Coordinate with the BMS and IMD indicators within one second of GLVMS turn-on. The example holds all three outputs high for 3 s, within the 2–6 s window. Then PE11 stays low. The hardwired circuit alone controls normal RML behavior.

Call every millisecond and write roll_hoop_bsrr(mask) to GPIOE->BSRR. Pass healthy only for fresh, validated, fault-free BMS and IMD states. Healthy selects solid green. A fault selects red at 4 Hz and 50% duty. The example also uses the fault pattern for invalid status. Integrate GLV detection, actual fault polarity, the shared startup event and an independent watchdog before use. MCU reset with GLV already present must not restart the check.

With traction power isolated, use a fused, current-limited GLV fixture. Test each return independently, both RML sinks separately and together, synchronized startup, release during simulated RML flashing, reset mid-check, USB power transitions and BMS/IMD fault transitions. Confirm no cross-lighting and measure the actual load currents. The host test exercises logic and GPIO masks only.

## Power and reset

U512 and U513 are separate NCV8184 tracking regulators with a shared vehicle-only 7 V source and 5 V reference. Both returns use GLV ground. Verify each short circuit independently and watch the other channel and ADC reference during the fault.

D542 and D543 steer vehicle 5 V and USB VBUS into [U503](https://www.ti.com/lit/ds/symlink/tps563300.pdf) for the shared 3.3 V logic rail. USB can power the MCU, ESP32, IMU, SD, INA226, reset input pull-up and CAN logic interfaces. CAN bus drivers, ADC and pedal supplies require vehicle power. USB shares ground. Check diode leakage, voltage drop, temperature, USB inrush and source current limits with ESP32 and SD peaks. With USB alone measure the unpowered rails, then test both power transition orders. [U520 and U521](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf) buffer drive into the vehicle-only ADC domain. Leave PA6 floating as an input without pulls when the ADC is off.

J102 alone accepts a normally open switch to ground. PE8 reads it and PE7 drives Reset_Latch. Firmware must hold PE7 low at startup, during USB-only operation, after a fault and when status is stale. Require a fresh release and press after vehicle power returns. PA0 monitors V7 through 47 kΩ / 15 kΩ. Four digital inputs monitor the shutdown signals. These signals alone cannot establish all shutdown conditions. The [pickup interlock](relay-pickup.md) needs a J102 edge followed by a PE7 rising edge during the permitted window. Test with traction power isolated.

## Fault telemetry

Use [U201 GPIO inputs](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf#page=59) with internal pulls disabled. Each discrete level shifter in sections 07, 22 and 23 inverts its input. The following states assume valid vehicle power and the expected upstream polarity.

| MCU net | Vehicle signal | U201 pin | Healthy | Fault |
|---|---|---|---|---|
| IMD_FLT | IMD_FAULT, J301.34 OKHS | PC2, 17 | Low | High |
| BMS_FLT_N | BMS_FAULT, J301.41 | PA1, 21 | High | Low |
| BSPD_FLT | BSPD_PERMIT, R105.2 | PC3, 18 | Low | High |
| PRECHARGE_FLT_N | PRECHARGE_FAULT, J301.35 | PB1, 33 | High | Low |

Q250–Q253 use the same [AO3400A](https://www.aosmd.com/res/datasheets/AO3400A.pdf) as the lamp outputs. Each drain has a 47 kΩ pull-up to 3.3 V and feeds its GPIO directly. Two 240 kΩ resistors in series and a 240 kΩ pull-down set the nominal gate voltage to one third of the actual input. A 12 V signal gives 4 V at the gate. With a 14 V rail and a 10 kΩ pull-up, a released BMS or precharge output supplies about 19 µA to the monitor, giving approximately −0.19 V gate-to-source on Q107 or Q108.

The 10 nF filter and 160 kΩ equivalent resistance give a nominal 1.6 ms time constant before MOSFET capacitance and source impedance. D250–D253 clamp negative gate excursions only. Check positive transients against the ±12 V gate limit. The datasheet specifies on-resistance down to 2.5 V gate drive. Check the loaded high level at each input, especially BSPD_PERMIT at minimum vehicle voltage. A 9 V input gives about 2.96 V minimum at the gate with 1% resistors, ignoring leakage.

With traction power isolated, confirm fault polarity, healthy and disconnected levels, PMOS off-state margin, leakage at temperature and minimum detectable pulse duration. Treat missing vehicle power as invalid data. These signals report incoming conditions. They do not confirm latched contact position. CAN reporting requires firmware to normalize polarity and capture transient faults.

## Controller bring-up

- [STM32G474VET3](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf) uses a 16 MHz crystal and battery-backed VBAT. Use SWD on J206 with ground, 3.3 V reference, SWDIO and SWCLK in pin order. J207 carries USB-C data and bench power.
- CAN1 uses PD0/PD1 and CAN2 PB5/PB6. The standby inputs have pull-downs. PD2 and PD3 are unconnected. Leave JP501 and JP502 open until endpoints are known. Bridge both halves only at an endpoint.
- I²C1 uses PA15 and PB7 for the INA226. PB6 is CAN2 TX. USART2 PA2 goes to ESP32 IO22 and PA3 receives from IO21. J202–J204 retain ESP32 access.
- SPI1 uses PA4–PA7 and PC4 reset for the ADC. SPI2 uses PB12–PB15 for J205 microSD with PD8 detect and PD9 active-low enable. SPI3 uses PC10–PC12, PC6 chip select and PB0 interrupt for the [LSM6DS3](https://community.st.com/ysqtg83639/attachments/ysqtg83639/stm32-mcu-products-forum/89677/2/%5BATT%5D11987.pdf#page=18). Its clock and data input are pins 13 and 14.

## Verification and open items

KiCad 10 exported the installed project with zero ERC errors. Of 132 warnings, 100 concern off-grid endpoints, 9 library differences, 21 relay pins, one grounded IMU SDX pin in mode 1 and one isolated label on FAN_PWM at J301.31.

The motherboard with electronic branch protection exports 524 components and 459 nets. See [the fuse schedule](glv-protection.md). Sheet 8 monitors F401–F409 and the shutdown path. VCU section 04 has two programmable LEDs on PE0 and PE2. Sections 24–26 show the local supplies, color key and three buffered faults. PE1 and PE3–PE6 are available. The temperature update changes the net assignments of J301 pins 28 and 30 and U505 pins 12 and 14. The two shutdown links join J301.54 (SDC_HVIL_OUT) to J301.48 (SDC_Roll) and J301.49 (SDC_Roll_Return) to J301.13 (SDC_Front). Verify the external interlocks and switches against the harness before energizing. The new component pad numbers match the assigned KiCad footprints. The custom 3D models reference the sibling DDAQ directory. J301 has the project-local DRC23-64PAA footprint. PCB layout, firmware integration and physical validation remain open.
