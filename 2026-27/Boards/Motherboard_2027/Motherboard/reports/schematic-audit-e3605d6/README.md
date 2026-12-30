# 2027 ECU motherboard decision review

**Hold the harness drawing, final routing and vehicle power-up.** The highest risks are conflicting connector assignments, unverified brake sensor calibration, unverified relay dropout on short trips, and unverified cooling feeder protection. Resolve those before treating the design as a release candidate.

This review covers the [working schematic](../../Motherboard.kicad_sch) after the local merge over e3605d6. It includes eight sheets, 538 exported components and 424 named or generated nets. The legacy Cooling_Control sheet is disconnected. The [PCB](../../Motherboard.kicad_pcb) is empty. Findings about the installed car are conditional on the actual harness, hardware and firmware. No hardware was energized or tested.

## Decisions for the next design meeting

These are suggested owners. The last column describes what would close each decision.

| Order | Bring to the meeting | Decision and evidence needed |
|---|---|---|
| 1 · Harness and electrical | As-built pin list, both plug drawings, harness revision and photos of cavity markings | Establish what CHK numbers mean. Sign off one pad-to-cavity-to-destination schedule including J304, the roll board and the HVBP. Verify every conductor with power removed. |
| 2 · Brakes and BSPD | Both sensor part numbers, hydraulic pressure versus voltage traces, harness drops and minimum repeatable hard-brake signal | Select the correct transfer function and approve a threshold band with positive worst-case margin. Define mechanical engagement separately. |
| 3 · Accumulator and BSPD | Actual pack configuration, external transducer identity, position, polarity, channel, excitation and test loop | Approve the independent CH1 path, usable current range and earliest acceptable trip. Show a trip under worst-case conditions and independent sensor-fault response. |
| 4 · Shutdown and controls | Complete vehicle shutdown drawing, relay and contactor coil data, fault truth table, reset location and state diagram | Decide how to physically prevent automatic restart, how to start normally and how to retain faults. Demonstrate each shutdown device acting alone. |
| 5 · GLV and cooling | Battery limits, prospective fault current, wiring, fan and pump labels, measured startup/stall waveforms | Validate the J303 feed and return paths, source fuses and control-loss behavior. Approve a simultaneous-load and thermal budget. |
| 6 · Firmware and vehicle controls | Pedal curves, selected inverter and dash, CAN database and timeouts, master-switch and service-power policy | Assign torque authority, signal validity, fault retention, ready action and indicator ownership. Verify failure timing at the motor controller. |
| 7 · PCB and sourcing | Approved BOM, connector fit drawings, enclosure, mounting and environmental limits | Close missing packages, component substitutions, thermal paths and routing constraints. Reproduce the complete project from a clean checkout. |

## 1. Harness and companion boards

**The harness data cannot be used as a build list yet.** The [position comparison](connector-comparison.tsv) covers 102 pads across J301–304, J102, J206 and J207. It compares the [master harness, Motherboard tab](https://docs.google.com/spreadsheets/d/1uotDbN3Er6caeTzkFsDw1RrS0Ayrcd4nQHYzwXeCp2w/edit?gid=1116651033) with J301 by equal number. Positions 1–26 match symbol functions. All 35 positions from 27 through 61 differ, and 62–64 have no CHK entry. This is a documented numbering conflict. It does **not** prove 35 physical miswires. CHK could denote an intermediate connector. Obtain its crosswalk.

| J301 pad | Candidate 40-way cavity | Working circuit | Harness at same CHK number |
|---|---:|---|---|
| 31 | 7 | NC, fan moved to J303.3 | CAN1 low |
| 32 | 8 | Pump signal | CAN1 shield |
| 33 | 9 | NC | Accumulator shutdown |
| 36, 45 | 12, 21 | CAN1 high | Accumulator and roll 12 V respectively |
| 41 | 17 | BMS low-true permit | CAN1 shield |
| 52 | 28 | Switched buzzer return | Inverter battery positive |
| 60, 61 | 36, 37 | Shutdown-derived inverter enable and ground | Fan and pump commands |
| 62–64 | 38–40 | Auxiliary analog, red and green returns | Absent |

The [local cavity schedule](../J301-DRC23-64PAA.tsv) uses 24-way and 40-way plugs, with pad 25 restarting at cavity 1. J301.31 is now NC. The [I/O list](https://docs.google.com/spreadsheets/d/190287Ratf-fGomco7kzLTE0tD0-8VK3C9eGdgjLFa34/edit?gid=0) also still calls for FAN_PWM, Roll_GND and an accumulator current signal. Confirm mating face versus wire side, keys, seals, crimp size, panel clearance and actual ground returns. Never use the provisional comparison as crimp instructions.

- **Roll hoop.** The [passive schematic](../../../../Rollhoop_2027/Roll_Hoop_Board.kicad_sch) puts CAN_H on J2.2 and CAN_S on J2.12. The [PCB](../../../../Rollhoop_2027/Roll_Hoop_Board.kicad_pcb) swaps them. J1.5 is RLH_PWR in the schematic and +12V on the board. With R301 fitted the shield is grounded. Reconcile before connecting CAN. Verify the separate GLV return, J301.52 to J2.7, .63/.64 to J2.5/.8, .50 to J1.1 and .51 to J1.5.
- **Accumulator.** The current [HVBP netlist source](../../../../Motherboard_HVBP_2027/Motherboard_HVBP_2027/Motherboard_HVBP_2027.kicad_sch) connects Q7.3 to J6.4 and Q3.3 to J6.5. The old split-net warning is resolved. Confirm this exact board is installed and map J301.35/.41 to the two sinks, .39 to J6.1 and .40 to J6.3. Determine who supplies IMD status and power. J6 has no named IMD output. Reconcile J6 charge and fan functions and the return path with the vehicle drawing. Do not assume an Orion interface has the same behavior.

## 2. BSPD and brake inputs

[Sheet 2](../../ECU_Sheets/BSPD.kicad_sch) is a hardware comparator and timer circuit. The following are nominal screening calculations for ideal sources and a 5 V reference. They are not acceptance limits.

**Brake sensor identification changes the decision.** The drawing specifies [AiM X05PSA02000P18](https://aimsportsystems.com.au/download/doc/eng/sensors/pressure/Datasheet_Pressure0-2000PSI_100_eng.pdf), 0.5–4.5 V over 0–2000 psi. The [earlier hardware record](../../BSPD_2027/reports/brake_sensor_evidence.md) identifies [X05SNP13520](https://www.aim-sportline.com/download/doc/eng/sensors/oldies/Datasheet_BrakePressure0-2000PSI_101_eng.pdf#page=10), 1–5 V over 0–135 bar. The [bring-up plan](https://docs.google.com/document/d/1-hWRz_FmtBnDuYXs2EVz5ry1UZsw0dwkWV-l18OjcLQ/edit) describes a 0.52 V rest signal. Read the installed labels and collect fresh measurements with the motherboard connected.

| Check | Result | Engineering consequence |
|---|---|---|
| R18/R19 and R20/R21 | About 0.357–4.695 V raw window using the 2:1 input divider | R18 now agrees with its 270 kΩ part record. A valid 5 V sensor can exceed the upper window. Verify both signal limits and wire faults. |
| R22–25, R16/17 | Rising trip ≈ 10 × 10/61.1 × (1 + 15/2200) = 1.648 V | About 574 psi (39.6 bar) with the drawn sensor or 21.9 bar with the older one. The modeled upper trip is 1.703 V, about 47 mV below the 1.750 V limit and 97 mV below the reported 1.80 V hard-brake signal. |
| Shared brake signal | R16+17 in parallel with R565+573 gives approximately 14.3 kΩ near DC | Verify source drive, harness ground offset, 3.3 V rail off and VCU clamp faults. A grounded ADC-side node loads the sensor through 20 kΩ. Verify the BSPD still acts independently. |
| J304.1 and R3/4, R9–12 | 5 × 20/34 × (1 + 6/4700) ≈ 2.945 V. At 40 mV/A and 2.5 V zero this is 11.12 A | At the [team baseline](https://docs.google.com/document/d/1Qq9bgbl9yOrzYioZ0uWFrxBNTCl0yD4mjaI1cqCgxd0/edit) of 360 V nominal, 5 kW is 13.89 A. The intended early setting corresponds to 4.00 kW. If the older 10 mV/A CH2 were connected here the same threshold would be **44.5 A**. Verify channel and direction physically. |
| R27/C12, U6 and K106 | 39 kΩ × 10 µF × ln 2 ≈ 270 ms to half reference | Measure actual contact opening including sensor delay, capacitor variation and flyback. Check brief faults, interrupted overlap and recovery. The RC alone cannot prove the 0.5 s requirement. |

**Hard-brake threshold at TP8.** R22 is now [51.1 kΩ ±0.1%, 0805](https://www.lcsc.com/product-detail/C865541.html). With the integrated sheet’s R16, R17 and R22–R26 values, the [DC model](../../BSPD_2027/reports/analyze_circuit.py) gives 0.818 V nominal at TP7 and 1.648 V rising / 1.580 V falling at BRAKE_RAW. The modeled rising range is 1.585–1.703 V over −20 to 85 °C. This includes resistor tolerances and drift, reference tolerance and drift, comparator offset, input bias and output low voltage.

Measure TP8 as Hard_Brake asserts over temperature and supply extremes. Confirm a rising trip at or below 1.750 V and check for early trips during ordinary braking. Clamp and PCB leakage, reference loading, self-heating and installed sensor error remain outside the model.

The [DHAB S/134](https://www.lem.com/sites/default/files/products_datasheets/dhab_s_134.pdf) has ±50 A and ±200 A measuring ranges. Confirm saturation, recovery and fault-window behavior at peak vehicle current. CH1 sees approximately 20 kΩ and C16. CH2 feeds R570, R578 and C578 on the STM32 side, about 50 kΩ at DC. Check the sensor's capacitive load limits including wiring. J304.3 comes from U9. U10 supervises approximately 4.83–5.17 V on the board, with a shared U2 reference. This cannot see every remote ground or supply failure. Confirm the external sensor is distinct from the BMS sensor.

Require measured trip bands over voltage, temperature and fault cases with the MCU inactive. Test signal, return and supply opens and shorts individually, including in-range faults and the two channels interacting. Trace J301.43/.44 through J302.3/.4 to the actual current-injection loop. Document polarity, turns, ratings and accessible CS+ and CS− test points. Use the event-approved motor-disabled inspection procedure. See EV.8.7.1–6.

## 3. Shutdown, reset and vehicle power

**Relay pickup now requires a hardware window.** [Sheet 3](../../ECU_Sheets/Relay.kicad_sch) uses a fresh J102 press, four gate checks and a PE7 rising edge to qualify pickup. Q112 sits in series with Q103. A recognized trip cancels pickup. The four self-hold contacts still require sufficient interruption time to open. See the [logic and fixture checks](../relay-pickup.md).

- Confirm the switch is outside driver reach. Separate normal unaided startup from service reset. Test short trips, J102 ground faults, held PE7, MCU restarts, brownouts and TSMS/button cycling. Verify retained indication and contact state. Review EV.8.1–2 and EV.10.1.
- J301.34 IMD and BSPD permit must go high to enable. J301.41 BMS and .35 precharge must sink low. Healthy PC2/PC3 read low and PA1/PB1 read high. Confirm remote startup, ground loss and open-wire states. HVBP U8 must establish a healthy precharge permit before waiting for SDCin, or K107 can prevent its own startup. Verify the actual U6/U8 state machines.
- Follow F409 → K106 → K105 → K104 → K107 → J301.53 → external HVIL → .54/.48 → roll → .49/.13 → front → .14/J302.1 → enclosure → J302.2/.39/.60. Obtain the missing external switch, inertia, BOTS, interlock, TSMS and coil diagram. Verify ordering, independent normally open interruption, no backfeed through inverter enable or other loads, interruption ratings, free rotation and discharge to LV within five seconds. Verify F409 2 A against actual coil pickup pulse, hold current and repeated operation. Check [HF42F contact geometry](https://datasheet.lcsc.com/datasheet/pdf/c3b9f3d83570a1e11c482013a6daf972.pdf?productCode=C165254) and DC inductive rating against the fitted part.
- J207 VBUS can feed U503 via D543. J206.2 exposes 3.3 V and BAT201 feeds U201.6. Decide whether to physically isolate service power and how to treat RTC backup in competition. Verify complete GLV shutdown in every permitted configuration under EV.8.9.2. Confirm chassis bond and service isolation separately from shield links.

## 4. Distribution, electronic fuses and cooling

**Fan power moved to [J303](../J303.md).** [Sheet 5](../../ECU_Sheets/Power_Managment.kicad_sch) retains F430 (10 A) and U403 ahead of J303.3. Fan ground returns via J303.4. [C428 and C429](../glv-protection.md#fan-supply) supplement C425 on FAN_FUSED. The [brush capacitor and optional ferrite](../J303.md#brushed-fan-harness) are harness parts. Verify inrush, stall, thermal limits, simultaneous loading, fuse coordination and cable drop before release. The 7 A fan design point still counts against the 15 A main fuse.

**Pump motor power is separate.** Route a GLV master-switched, source-fused supply to J303.5. J303.6 feeds the pump. Pump return goes directly to GLV distribution. The link bypasses F400 and R401. J301.32 is PWM only.

| Circuit | Evidence | Required decision or check |
|---|---|---|
| Main GLV | J303.1 → F400 15 A → Q401 → R401 1 mΩ → LV_12V. At 15 A the shunt drops 15 mV and dissipates 0.225 W. | Supply min/max, charging voltage, fault current, cable length, upstream fuse, ambient and simultaneous fan, inverter, dashboard, accumulator, lamp and coil demand. A 7 A fan leaves 8 A of nameplate capacity before derating. A sum of fuse ratings is not a load budget. |
| Branch fuses | F404 5 A dashboard, F406 3 A accumulator, F407 3 A roll, F409 2 A shutdown, F410/411/412 2/4/3 A backups | Confirm actual inserts, DC interrupt rating, reduced conductor taps and upstream coordination under EV.7.6. Include external pump motor and IMD supply protection. Check F406 against HVBP F7. |
| [Electronic fuses](../../ECU_Sheets/Electronic_Fuses.kicad_sch) | F401/402 brake feeds 0.10 A each, F403 transceiver 0.75 A, F405 DAQ 2.50 A and F408 inverter 2.25 A nominal per [project schedule](../glv-protection.md). F405 uses 12 kΩ ∥ 18 kΩ and F408 uses 16 kΩ ∥ 16 kΩ. | Verify both parallel pairs fitted, latch/retry behavior, ramp limits, external backfeed and thermal relief. Check [TPS26601](https://www.ti.com/lit/ds/symlink/tps2660.pdf) RTN islands versus [TPS26630](https://www.ti.com/lit/ds/symlink/tps2663.pdf) grounded pads. Confirm KL30 and KL15 may share one feed at .58/.59. |
| Fan command and diagnosis | PB13 drives both IN and DEN via R425/R426. PB12 reads IS through R427/R428/C426. With nominal 20,000 ratio and 1.2 kΩ, 6 A yields 0.36 V. | [BTS7004](https://www.infineon.com/assets/row/public/documents/10/49/infineon-bts7004-1epp-datasheet-en.pdf) sections 5, 8 and 9 describe diagnostics and latch behavior. The tied signals cannot independently request off-state diagnosis or a DEN pulse with IN low. Decide if a separate GPIO is needed. Verify fault limits, sampling phase and firmware response. |
| Fan speed | J303.3 supplies switched power and J303.4 returns fan current. The [cooling notes](https://docs.google.com/document/d/14Y1PNu4MC4wJy1WB-prKor_RZ-DdkdGasuos_e0BNe8/edit) describe a fan without a logic input. | Assume on/off only until the exact motor permits supply PWM. Validate switching loss, repetitive current and temperature of D423, a 5 A nominal freewheel part, versus actual duty and motor type. No separate PWM wire exists. |
| Pump and coolant | PB14 drives Q402, sinking J301.32 when high. R412 is DNP. PB11/PB2 sense two thermistors with 1 kΩ pull-ups to VDDA and 4.7 kΩ series resistors. | Obtain pump model, return, external steady power, pull-up, wake timing, polarity, frequency and reset behavior. Confirm actual thermistor curve, permissible self-heating, open/short bands, flow supervision and overtemperature response. The prior PD12 and 10 kΩ/5 V assumptions are obsolete. |

[INA226](https://www.ti.com/lit/ds/symlink/ina226.pdf) U402 monitors the shared bus at address 0x40. Verify Kelvin pickup, address conflicts, calibration and operation with 12 V present but 3.3 V absent. Account for transient and reverse-polarity paths. Q103/Q107/Q108 can see nearly full rail magnitude across the gate. The [AO3407A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3407A.pdf) gate limit is ±20 V. A [representative SMBJ18CA](https://www.littelfuse.com/assetdocs/tvs-diode-catalog?assetguid=5e26c1d4-63ea-4a4a-b528-cff4330cd7ff#page=45) can clamp at 29.2 V at its specified pulse current. This comparison flags a margin question, not a measured rail peak. Check actual D401, Q401 conduction, local clamps, gate voltages and rail surge waveforms.

## 5. VCU, network and torque authority

[Sheet 4](../../ECU_Sheets/VCU.kicad_sch) uses the STM32G474 internal ADC. Use the [100-pin netlist](U201.tsv), [ST pin and ADC tables](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf) and [silicon errata](https://www.st.com/resource/en/errata_sheet/es0430-stm32g471xx473xx474xx483xx484xx-device-errata-stmicroelectronics.pdf) for the firmware allocation.

| Interface | Present implementation | Close before integration |
|---|---|---|
| Brakes, pedals, supplies | PA3/PC4, PA2/PA6, PA4/PC5 respectively. PC0 is AUX_AN1 even though named CURRENT1_ADC. PC1 is J304.2 CH2. | Freeze signal ranges, overload limits, ADC channel sequence, sample time and stale-data detection. The 20 kΩ/30 kΩ dividers give 0.6 gain, 12 kΩ source and 1.2 ms nominal RC with 100 nF. A 5 V sensor yields 3.0 V. At 5.5 V headroom is exhausted for nominal 3.3 V. Verify injection and back-power with the MCU rail off. CH2 nominally reads 1.5 V at zero and 6 mV/A at 5 V excitation. No separate LEM rail ADC measurement is evident. |
| APPS and BSE | U512/U513 separately buffer a shared TRK_REF. Separate ADC channels observe the feeds. | Obtain actual pedal transfer curves and failure limits. Prove raw separation above 10% travel, open-to-zero behavior, normalizing and independent disconnects. Test common reference failure, cross-shorts, frozen ADC sequences and rail faults. Under T.4.2–3, qualifying faults persisting beyond 100 ms require complete power cutoff. |
| Brake override | Hardware BSPD and electronic torque logic have different thresholds. | EV.4.7 calls for immediate cutoff with mechanical engagement and pedal above 25%, retained until below 5%. Verify at the inverter, including CAN latency and timeout. Do not reuse the BSPD pressure threshold or 100 ms filter. Define the single torque-command authority and watchdog behavior. |
| Supplies | U509 → V7 → U502 → +5V. D542/D543 feed U503 from +5V or USB. U503 uses R686/R687. | Validate [LMR33630](https://www.ti.com/lit/ds/symlink/lmr33630.pdf) and [TPS563300](https://www.ti.com/lit/ds/symlink/tps563300.pdf) startup, rail sequencing, ripple, load and brownouts. U509's stored datasheet URL names TMI88221 despite [C2866787](https://www.lcsc.com/product-detail/C2866787.html) identifying LMR33630ADDA. Verify the exact orderable part. Check [NCV8184](https://www.onsemi.com/download/data-sheet/pdf/ncv8184-d.pdf#page=8) output capacitor stability on U9/U512/U513 with cable loading. |
| CAN and peripherals | CAN1 PD0/PD1 fans out to five external pairs including J302. CAN2 PB5/PB6 leaves at .22/.23. JP501/502 drawn open. IMU uses SPI3, PC6 and PB0. PA15/PB7 serve U402. | Approve bus trunks, end terminations, stubs, shields, speeds, IDs, fault deadlines and dash/inverter ownership. Check unpowered transceivers, USB enumeration, SWD recovery, boot straps, crystal startup and exact U202 variant with SDX/SCX grounded. |

## 6. Indicators and driver actions

- [Roll hoop](../../ECU_Sheets/Roll_Hoop_Light_Control.kicad_sch). PE9/PE10 control red/green, PE11 adds a parallel lamp-check sink on J301.40/.50 and PE13 sinks both buzzers. Confirm active sounders, combined currents, reset defaults and shorts. Bound the override so a stalled MCU cannot mask hardwired RML behavior. Verify two amber lights, 0.66–1.33 Hz at 50% duty from 60 V, off below 50 V, sensed outside the battery container. Check the actual RML installation and voltage source against EV.6.2 and EV.7.5.4.
- [Indicators](../../ECU_Sheets/Indicators.kicad_sch). D701–708 monitor branches. D709–714 monitor shutdown voltage via two 4.7 kΩ resistors and a series diode per tap. D113–116 indicate coil voltage. These cannot establish contact closure. D6 and D761–763 show board-local conditions. Identify the seated driver's separate red BMS and IMD lamps, retained fault source and sunlight test. Check red TSSI flashing at 2.5–5 Hz, 50% duty, green off for either fault, plus simultaneous lamp check starting within 1 s and lasting 2–6 s. See EV.6.1, EV.6.3, EV.8.3 and EV.8.6.
- **Ready action.** J102 is service reset. Identify the independent driver request, trusted TS-active feedback, mechanical brake signal, loss-of-comms policy and separate brake light. Require all three ready conditions concurrently. Verify 1–3 s continuous ready sound and at least 80 dBA fast under EV.10.6–7 and IN.10.3.
- All three supplied C example tests passed locally. Additional host checks showed that 20 ms released then a permanent low with permit true makes [manual_reset.h](../manual_reset.h) emit a 50 ms pulse. [roll_hoop.h](../roll_hoop.h) returned red at 4000 ms and green at 4001 ms when its live health input recovered. The caller must supply retained state and valid input semantics. These helpers do not establish installed firmware behavior.

## 7. Release evidence and limits

The [component check](component-check.tsv) contains every exported reference. Of 538, 22 mechanical or test items are excluded from the BOM and R412 is DNP. All 538 have matching netlist pin numbers and local footprint pad sets. This checks identifiers only. It cannot validate orientation, physical fit, polarity or current capacity. Sixty-seven BOM-included references lack populated MPN or LCSC fields in the categories checked. Some have usable value strings. Resolve the flagged rows and keep holder and fuse insert orders separate. Old sourcing files, LED BOM, VCU images and bench targets predate this merge.

The [ERC register](erc.tsv) has zero errors, 100 off-grid endpoints, 21 relay pin-type warnings, one U202 SDX warning and nine library mismatches involving ground symbols and AO3400A devices. Review the cached pins before updating symbols. The project ignores single global labels, four-way junctions, simulation-model issues and footprint filters. There were no one-pin nets except explicitly unconnected ones.

**Reproducibility.** Include ECU_Libraries/Reset_Guard.kicad_sym, sym-lib-table, the working fp-lib-table, Indicators, Electronic_Fuses and Roll_Hoop_Light_Control sheets, J301 footprint and STEP model, J303 footprint and the custom VCU LED footprint when sharing. Several are untracked. Run the checks below from the motherboard directory using KiCad 10.0.6. [Fingerprints](sources.sha256) identify the reviewed inputs.

```sh
shasum -a 256 -c reports/schematic-audit-e3605d6/sources.sha256
kicad-cli sch erc --format json -o /tmp/ecu-erc.json Motherboard.kicad_sch
kicad-cli sch export netlist --format kicadxml -o /tmp/ecu.xml Motherboard.kicad_sch
```

**Review boundary.** [Formula SAE 2027 V1](../../../../../FSAE_Rules_2027_V1.pdf) and the [official SAE resource index](https://www.fsaeonline.com/page.aspx?pageid=5ade9b01-8903-4ae1-89e1-489a8a4f08d9) are the rules basis. Confirm event amendments and interpretations. The review covers the active hierarchy and targeted companion interfaces, not full HVBP, inverter or vehicle qualification. Required next evidence is the approved interface drawing, measured low-voltage fault and thermal results, then supervised vehicle verification under team procedures. No design, purchasing or fabrication release is implied.
