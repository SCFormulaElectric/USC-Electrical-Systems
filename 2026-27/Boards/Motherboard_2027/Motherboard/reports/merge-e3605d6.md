# Motherboard 2027 schematic merge

The active [schematic](../Motherboard.kicad_sch) uses the STM32 internal ADC and the fan and pump circuits from e3605d6. Both incoming commits, dda6d74 and e3605d6, were authored by thutapea. The local changes came from stash 73ff8d2 and the existing local project files.

## Active design

| Function | Merged connections |
|---|---|
| Fan | PB12 senses current, PB13 enables U403. F430 feeds the switch. The [J303 revision](J303.md) moves FAN_12V from J301.31 to J303.3. J303.4 returns fan current. |
| Pump | PB14 controls Q402. J301.32 carries inverted PWM. The separately fused pump supply passes from J303.5 to J303.6. R412 remains DNP. |
| Thermistors | J301.27 and .29 feed PB11 and PB2 through the upstream input circuits. J301.28 and .30 return to GND. |
| BSPD and telemetry | J304.1 feeds the BSPD alone. J304.2 feeds PC1 through R570. PC0 reads J301.62 AUX_AN1. J301.33 stays NC. The upstream ADC net names CURRENT1_ADC and CURRENT2_ADC correspond to AUX_AN1 and LEM CH2 respectively. |
| Roll hoop | PE9, PE10, PE11 and PE13 drive the dedicated light and buzzer sheet. J301.52 is Speaker_Out. |
| Indicators | The local fuse, shutdown, relay, fault and programmable indicators remain. The old ADC and SD supply indicators D752 and D756 left with those rails. |
| Power | The local branch protection and electronic fuses remain. LV_12V supplies the fan switch. Pump motor current bypasses F400. |

The incoming fan and pump references changed to avoid collisions with the local protection circuits. F410 became F430, C405–407 became C425–427, D403–405 became D423–425 and R405–411 became R425–431. The local F410 still feeds the brake 1 branch.

## Earlier design and checks

The older VCU report, LED BOM, drawings and cooling notes describe the pre-merge design. The ADS8688, ESP32, SD card, JTAG header and PD12 pump circuit are absent from the active hierarchy. Cooling_Control.kicad_sch remains on disk. The local backup archive contains both original schematic sets. The stash covers the seven overlapping files only.

KiCad 10.0.6 exported 8 sheets and 490 components. ERC reported zero errors and 131 warnings, all present in the local baseline. These comprise 100 off-grid endpoints, 22 pin-type warnings and 9 library symbol mismatches. The active project depends on the local Indicators, Electronic_Fuses and Roll_Hoop_Light_Control sheets and local libraries.

The PCB and firmware were unchanged. The combined LV_12V load including the fan, fuse coordination, ADC scaling and shared brake input loading still need engineering review and bench verification.
