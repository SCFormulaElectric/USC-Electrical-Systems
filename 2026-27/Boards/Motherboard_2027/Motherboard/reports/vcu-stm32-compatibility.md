# Can the existing VCU firmware run the 2027 motherboard?

**Hold vehicle integration and freeze the missing interfaces before routing. Keep the STM32G474.** The [firmware reviewed](https://github.com/SCFormulaElectric/vcu_stm32/tree/04c1e50f8c1f82b0492a9dbe49090c327cf665fb) targets an STM32F407VET6. Its image is incompatible with U201. The G474 has viable pins for both CAN buses, the internal ADCs, cooling, SWD and the IMU. A port can reuse much of the application logic. The hardware decisions below determine whether that port can observe the vehicle state and control the intended loads.

Reviewed the [saved motherboard](../Motherboard.kicad_sch) including local changes over `e3605d6` and its [integrated VCU](../ECU_Sheets/VCU.kicad_sch). The [standalone project](../../../VCU/VCU/VCU.kicad_sch) and the [nested copy](../VCU/VCU/VCU.kicad_sch) both export an F405VG with key GPIOs marked unconnected. They do not describe the revised controller. The motherboard PCB file contains no layout. All J301 numbers below are **KiCad pads**. Confirm plug, mating face and molded cavity separately.

[100-pin firmware comparison](vcu-stm32-pin-audit.tsv) · [Existing harness comparison](schematic-audit-e3605d6/connector-comparison.tsv) · [2027 rules V1](../../../../FSAE_Rules_2027_V1.pdf)

## Hardware decisions before routing

| Priority | Finding | Recommended change and acceptance test |
|---|---|---|
| 1 | **Driver request and tractive-system state are missing from the VCU inputs.** PA0 measures the regulated V7 rail. PA1 reads BMS health. J102 is a service reset. J301.39 and .60 share SDC_Accum, which has an indicator but no MCU readback. | Reserve a protected driver request input and a separate, fail-inactive status path. One candidate is PE3 for driver request, PE4 for shutdown return and PE5 for isolated TS-active feedback, all presently NC. Use a keyed auxiliary connector and suitable signal conditioning. Alternatively document a supervised dashboard request and verified inverter DC-link feedback over CAN. Keep the hardwired shutdown chain independent. |
| 2 | **Verify reset retention.** The [pickup interlock](relay-pickup.md) now requires a qualified J102 press and PE7 edge. Contact position remains unobserved. | Measure contact opening for short trips and verify no reclosure after fault recovery with PE7 high. Confirm startup sequencing separately. |
| 3 | **Brake input range is unresolved.** Both documented sensor options conflict with the current firmware. The independent BSPD needs validation with the installed sensor. | Confirm both installed part numbers, loaded rest voltage and actual engagement pressure. Recalibrate firmware in either case. Review R18–R25 against the actual sensor and worst-case hard-brake threshold before ordering. See the calculation below. |
| 4 | **Validate the [J303 power paths](J303.md).** F430 (10 A) and U403 feed J303.3. J301.31 is unused. Pump power crosses pins 5–6 on its own externally protected feed. | Confirm simultaneous load and derating, feeder protection, stall and startup pulses, copper temperatures and the 15 A F400 budget. PB12 software cutoff alone cannot protect a stalled MCU. |
| 5 | **Roll-hoop CAN and power assignments disagree.** The [schematic](../../../Rollhoop_2027/Roll_Hoop_Board.kicad_sch) assigns J2.2 to CAN_H and J2.12 to shield. The [PCB](../../../Rollhoop_2027/Roll_Hoop_Board.kicad_pcb) and [Gerber](../../../Rollhoop_2027/Fabrication/Roll_Hoop_Board-F_Cu.gbr) put shield on .2 and CAN_H on .12. J1.5 is isolated RLH_PWR in the schematic and +12 V on the PCB. | Reconcile the drawing, installed revision and harness before connection. With R301 fitted, a swapped shield can ground CAN_H. Check continuity from J1.7 to J2.12 and J1.8 to J2.2 on the reviewed PCB, and J1.5 to panel and buzzer positives. Confirm a separate GLV ground return. |
| 6 | **No dedicated brake-light output was found.** PE9/10 are the red/green status lights, PE11 is an amber lamp-check sink and PE13 is the sounder. | Document an independent brake-light circuit if one exists. Otherwise reserve an output such as unused PE6, a protected driver sized for the lamp and a harness contact. Confirm brake-light operation separately from status indication. See T.3.4. |

**Connector allocation.** J301.33 is deliberately NC after the current-sensor change. J301.62 is AUX_AN1. Neither is an approved ready input. Keep .33 isolated until both ends are revised and old sensor wiring is accounted for. A new connector avoids stranding multiple functions on one spare pad. The existing comparison flags potential power/CAN conflicts at .31 and .36 if older harness numbering is reused.

### Reset and fault polarity

The [relay sheet](../ECU_Sheets/Relay.kicad_sch) expects BMS and precharge to **sink for permission**. The [HVBP schematic](../../../Motherboard_HVBP_2027/Motherboard_HVBP_2027/Motherboard_HVBP_2027.kicad_sch) does connect Q3 to J6.5 and Q7 to J6.4. Confirm the installed controller drives each sink only while healthy, including at startup. J6 has no named IMD output. Identify the separate IMD source.

| Source | Raw permission | U201 healthy | U201 fault |
|---|---|---|---|
| J301.41 BMS via Q252 | Low | PA1 high | Low |
| J301.35 precharge via Q253 | Low | PB1 high | Low |
| J301.34 IMD via Q250 | High | PC2 low | High |
| BSPD_PERMIT via Q251 | High | PC3 low | High |

These are inferred states with GLV present. Validate each open wire, short, missing supply and startup interval. A ground short on either active-low external permission wire can mimic health. Check the independent shutdown design for that failure. Permit inputs can recover while a latched relay remains open. Sensing SDC_Accum alone cannot establish actual HV presence or TSMS position. Add protected, non-backfeeding feedback at the relevant points or prove equivalent independently sourced status. A BMS service command must never substitute for physical reset. See EV.8.1–2, EV.10.1 and EV.10.4–6.

### USB power and CAN2 at reset

**Resolve PA9/PB6 interaction now.** PA9 receives about 3.33 V from 5 V USB through R639/R640. [ST DS12288, pin-table note 6](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf#page=71) specifies that high PA9 can enable a nominal 5.1 kΩ dead-battery pull-down on PB6 at reset. PB6 is CAN2 TXD. R691 is 10 kΩ to 3.3 V, and R585 pulls U227 standby low. The two resistors alone give about **1.11 V**, below the [TCAN1044AV guaranteed high of 0.7 × VIO](https://www.ti.com/lit/ds/symlink/tcan1044a-q1.pdf#page=7), or 2.31 V. The transceiver's own bias and power sequencing affect the actual level. Whether this produces a dominant pulse remains unmeasured.

- Prefer moving VBUS detection to a spare suitable input with PA9 held inactive, or hold U227 in standby by hardware until an initialized MCU enables it. Check the standby bias against TI limits. Consider the same startup control for U226.
- Disable the unused UCPD dead-battery function early in the G4 port. Software cannot cover the reset interval. Scope PB6, STB and the powered bus with USB first, GLV first, both present, reset held and watchdog recovery.
- D543 allows USB to run U503 and the MCU with vehicle supplies off. D542 isolates the vehicle 5 V path. Consider a removable service-power link or a vehicle build with USB data only and protected VBUS sense. Review BAT201 and debugger injection against EV.8.9.2. Keep reset, sounder, lights and fan inactive on USB alone. Verify GLV loss even if the CPU remains alive.
- J206 exposes GND, 3.3 V, SWDIO and SWCLK. Add an NRST pad beside it for connect-under-reset recovery. Verify PB8 boot option bytes and S202 before relying on ROM recovery.

## Calculated brake and pedal behavior

The [BSPD drawing](../ECU_Sheets/BSPD.kicad_sch) names [AiM X05PSA02000P18](https://aimsportsystems.com.au/download/doc/eng/sensors/pressure/Datasheet_Pressure0-2000PSI_100_eng.pdf) and notes 0.52 V released. The [earlier team record](../BSPD_2027/reports/brake_sensor_evidence.md) names [X05SNP13520](https://www.aim-sportline.com/download/doc/eng/sensors/oldies/Datasheet_BrakePressure0-2000PSI_101_eng.pdf#page=10). I modeled both, assuming equal voltages at the two brake inputs after correct porting. Actual sensor identity and pressure remain unverified.

R565/R573 and R566/R574 are 20 kΩ series and 30 kΩ to ground. With a stiff source and 3.300 V reference, the expected 12-bit code is `round(Vsensor × 0.6 × 4095 / 3.3)`. I compiled the repository's [pedal_normalize](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Tasks/Task_Helper/pedal_plausibility.c#L3-L13) and applied the [400–3681 validity window](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Inc/Tasks/Critical/brake_pedal_plausibility_check_task.h#L22-L27) and current strict greater-than-100 brake check.

| Sensor output | ADC code | Result with unchanged constants |
|---|---:|---|
| 0.50 V | 372 | Invalid at nominal release |
| 0.52 V | 387 | Invalid at documented release |
| 1.00 V | 745 | Valid, 105/1000. Both released channels would satisfy the brake predicate |
| 4.50 V | 3350 | Valid, 899/1000 |
| 5.00 V | 3723 | Invalid at full scale |

The 1 V result alone cannot enable torque. Other gates remain, including an explicit commissioning lock. Define separate electrical fault bands, normalization endpoints, mechanical brake engagement and BSPD hard-brake thresholds. Brake 1 sees about 14.3 kΩ near DC from 20 kΩ in parallel with 50 kΩ. Verify source loading and clamp faults with the MCU powered and unpowered. The fitted 100 nF and 12 kΩ Thevenin resistance give about 1.2 ms per ADC input.

**Hardware threshold check.** R20/R21 imply an upper raw window near 4.695 V, incompatible with the full 5 V endpoint of the older option. With R22 at 51.1 kΩ, the [modeled upper trip](schematic-audit-e3605d6/README.md#2-bspd-and-brake-inputs) is 1.703 V against a 1.750 V limit. Verify the trip at TP8 and check for early activation independently of software. Keep J304.1 dedicated to the BSPD. J304.2 is VCU telemetry only.

The [APPS limits](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Inc/Tasks/Critical/throttle_task.h#L15-L21) correspond to approximately 0.806–4.995 V and 0.443–2.541 V at the connector. Verify actual transfer curves before changing resistors. Monitor PA4 and PC5 for excitation faults before ratio correction. U512 and U513 share TRK_REF. Validate independent opens, cross-shorts, simultaneous rail loss, sensor disagreement, and torque cutoff timing under T.4.2–3 and EV.4.7.

## Firmware changes that preserve the board

### Replace the platform layer first

[CubeMX](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/boilerplate_vcu.ioc#L38), [startup and peripheral initialization](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/main.c#L124-L181) and the [build script](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/tools/build.ps1#L107) target the F407. The referenced F407 linker script is also absent from the checkout and `*ld` is ignored. Generate and track a G474VET3 project with G4 startup, linker, clock tree, interrupt vectors, DMA/DMAMUX, HAL, watchdog and RTOS time base. Check the RAM map including the 64 KiB RTOS heap. Verify X201 at 16 MHz, USB at 48 MHz and actual CAN timing. Keep [VCU_TORQUE_ENABLE_COMMISSIONED at zero](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Inc/main.h#L72-L76) throughout bring-up.

**Avoid a literal GPIO port.** The [old pin definitions](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Inc/Peripherals/digital_pins.h) assume GPIOA. Both [boot](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/main.c#L536-L565) and [Error_Handler](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/main.c#L614-L640) drive PA3 low and PA4 high. On the new board those are brake 1 and pedal supply 1 sense nodes. PA2 is now APPS1 and PA6 is APPS2, so retire the old BMS pull-up and SPI1 setup. Update the CLI and error paths along with the state machine. Use named, polarity-aware board functions.

### Acquire coherent data

The [F407 scan](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/main.c#L272-L303) uses six PC0–PC5 ranks. On U201 these are AUX, LEM CH2, IMD fault, BSPD fault, brake 2 and pedal supply 2. The new pedal and brake pins require two ADCs. One candidate assignment from the [ST pin tables](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf) is below.

| Rank | ADC1 | ADC2 |
|---:|---|---|
| 1 | PA2 IN3 · APPS1 | PA6 IN3 · APPS2 |
| 2 | PA3 IN4 · Brake 1 | PC4 IN5 · Brake 2 |
| 3 | PB11 IN14 · Thermistor 1 | PB2 IN12 · Thermistor 2 |
| 4 | PC0 IN6 · AUX_AN1 | PA4 IN17 · APPS1 supply |
| 5 | PC1 IN7 · LEM CH2 | PC5 IN11 · APPS2 supply |
| 6 | PA0 IN1 · V7 | — |
| 7 | PB12 IN11 · Fan sense | — |

Use independent scans with a common trigger, confirm supported trigger sources and acquisition times, and only publish a frame after both DMAs complete the same trigger. Reject unequal sequence numbers, overruns, stale samples and errors on either converter. Preserve the existing [snapshot error latch](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Peripherals/adc.c#L25-L49). Replace numeric indices in every consumer and CLI printout. The existing 1 kHz trigger, 50 ms freshness check and 50 ms task intervals require end-to-end timing tests with CAN and inverter delay.

### Communications, cooling and outputs

| Interface | Porting work |
|---|---|
| CAN | PD0/PD1 support FDCAN1. Start with classic CAN at 500 kbit/s and standard IDs. PB5/PB6 support FDCAN2 at J301.22/.23. Current code starts only CAN1. Assign each node and bit rate explicitly. Port bxCAN filters, callbacks, mailbox abort and bus-off behavior, including cancellation of queued positive torque. Preserve zero-command priority. Confirm inverter command 0x0C0, status 0x0AB, provisional 250 ms freshness and independent inverter timeout. Check the unchanged-torque [100 ms resend suppression](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Tasks/Critical/motor_controller_task.c#L65-L76) against the required command period. |
| CAN wiring | J301 pairs 15/16, 36/37, 45/46, 55/56 and J302.5/.6 are the same CAN1. Avoid long branches. JP501/502 are open. Fit both halves of split termination only at physical endpoints. Verify each assembled bus and its shield separately. |
| Ready to drive | The [state machine](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Tasks/Critical/state_machine_task.c#L10-L105) polls three high-true inputs and expects R2D to stay high. Require a fresh driver action with actual TS-active evidence and mechanical brake engagement. Require another action after loss of permission. The [dashboard handler](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Tasks/CAN/can_receiver_task.c#L125-L128) is empty and [0x0A7 voltage is classified as unused](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Peripherals/can_rx_policy.c#L9-L21). Fresh fault status alone does not prove HV presence. |
| Indicators and sound | Replace the [two-output task](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Tasks/Misc/light_controller_task.c#L11-L24). PE9/10/11/13 high turn on low-side sinks for J301.63/.64/.40+.50/.52. The two-second sound flag has no physical driver in the repo and clears on entry to ENABLE. Synchronize PE13 with the actual ready transition and verify audibility. Retain BMS/IMD trip indication, synchronize lamp checks and bound PE11 independently so it cannot mask the normal hardwired amber function. See EV.6 and EV.10.7. PE0/PE2 can indicate CAN and heartbeat. |
| Cooling | The [task](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Tasks/Misc/cooling_task.c#L21-L49) logs temperatures only. Replace the [14.666 kΩ, 5 V formula](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Inc/Tasks/Misc/cooling_task.h#L8-L12) with the VDDA-referenced 1 kΩ pull-up relation, nominally `R = 1000 × code / (4095 − code)`. Reject opens and shorts first. Verify NTC curve and cold-end resolution. PB13 controls both IN and DEN. PB12 nominally reads 60 mV/A via R427, about 521 counts at 7 A using [Infineon's typical ratio](https://www.infineon.com/assets/row/public/documents/10/49/infineon-bts7004-1epp-datasheet-en.pdf#page=49). Verify sense errors, overload response and loss-of-cooling policy. |
| Pump | PB14 supports TIM15_CH1. Q402 inverts PWM at J301.32. Low releases the wire. [Power sheet](../ECU_Sheets/Power_Managment.kicad_sch) leaves R412 DNP for internally pulled-up pumps. Verify the installed model, pull-up voltage, wake sequence, frequency, physical duty, disconnected behavior and separate fused motor feed. |
| Other devices | Move the IMU to SPI3 on PC10/11/12 with PC6 chip select and PB0 interrupt. U402 is an INA226 on I²C1 PA15/PB7, address 0x40, 1 mΩ GLV shunt. No SD socket exists here. Remove SDIO/FatFs dependencies including PC12 clock and SD task setup, or specify a separate logger. USB PA11/12 can stay. Implement G4 USB device CDC, since the [weak transmit stub](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/Core/Src/Peripherals/usb_conf.c#L6-L17) discards data. |

## Verification and release sequence

1. **With power removed**, sign off harness continuity against the actual boards and check CAN_H, CAN_L, shields, returns, isolation from power and termination. Confirm which board owns each missing signal.
2. **With traction physically disabled**, use current-limited GLV, simulated sensors and dummy loads. Record reset, USB and brownout defaults. Check actual CAN traffic and transceiver bias before enabling any output.
3. Sweep inputs individually. Check channel identity, sensor supply faults, ADC skew and stopped DMA. Simulate every shutdown cause, stuck reset, recovered permission, stale CAN, bus-off and power cycling. Verify relay contact state, independent shutdown and absence of unintended re-enable.
4. Validate the hardware BSPD and brake engagement separately. Measure cooling inrush and continuous temperature, lamp check and ready sound. Capture commanded and actual torque-inhibit timing under load before any commissioning decision.

**Evidence and limits.** KiCad 10.0.6 exported eight sheets and 490 components. Motherboard ERC gave zero errors and 131 warnings, including 22 pin-type and nine symbol-library mismatches. Roll-hoop parity reported ten differences including the three net conflicts above. Both local fabrication ZIPs agreed with the PCB on those contacts. All seven host test groups listed in [test-host.ps1](https://github.com/SCFormulaElectric/vcu_stm32/blob/04c1e50f8c1f82b0492a9dbe49090c327cf665fb/tools/test-host.ps1) passed with the local C compiler. The additional brake check exercised the real normalization function and modeled the task predicates. This was a static review and host test, with no embedded build, flashing, physical measurements or inspection approval.

The pin comparison uses GPIO names across families. Its pad numbers refer only to U201. SHA-256 of the concatenated active schematic files in KiCad XML sheet order was `5421a5d7f94ad1800e4677abc190d83fa4b2488e19351c6ce1362e360044aab6`. The working tree includes local sheets. Preserve that hierarchy when sharing the port.
