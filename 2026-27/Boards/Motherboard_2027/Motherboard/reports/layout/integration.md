# VCU schematic integration

The upstream schematic revision is `f39a04bd0a10e44e67c02d7b2a543faaad61ebd3`, checked through `origin/main` at `e33f7a1`. The starting routed design is `07202b7`. Both project trees have identical CAD sources and board files. Their existing rule profiles remain separate. The merge of `e33f7a1` retains the completed board and the PE13 resolution from `905abaf`. The upstream PCB was a partial layout. Its 26 staging groups refer to different object IDs, so they remain in the upstream history. All HVBP and shared library changes were taken intact.

Both projects use the upstream 0.60 mm via minimum. One /USB_VBUS land beneath U223 grew from 0.55 to 0.60 mm at X10.8 Y85.75. Its 0.30 mm drill is unchanged. All 545 placements, 5,383 track segments and 1,043 via centers match `905abaf`. The same strict checks run on the refilled board and on an independent rebuild.

## Pin assignments

| U201 | Function | Connections |
|---|---|---|
| PE12, pin 43 | BSPD_BRAKE, digital input | Hard_Brake via R282 (0 Ω) and R283 (120 kΩ), R284 (240 kΩ) to GND |
| PE13, pin 44 | BUZZER_EN, active high | Existing R274, R275 and Q258 driver |
| PE14, pin 45 | BSPD_CURRENT, digital input | High_Current via R285 (0 Ω) and R286 (120 kΩ), R287 (240 kΩ) to GND |

The upstream current monitor used PE13. The routed design already drives the sounder there. Assigning the monitor to spare PE14 keeps the two circuits separate. The six upstream resistors R272–R277 map in order to R282–R287 to avoid the sounder references. See [MCU assignments](../vcu-stm32-pin-audit.tsv) and [sheet drawing](../vcu.png).

J208 is a vertical female measurement socket. Pin 1 is GND, pin 2 is +3.3 V, pin 3 is the VCU +5 V rail and pin 4 is V7. Pin 1 is on the right when looking down at the front with the harness edge below. Leave space above the socket for insulated probes. Never supply power or loads through J208.

## Bring-up limits

- Firmware must leave PE12 and PE14 as inputs without pulls. Check power-up and reset behavior. Keep PE13 low until the buzzer is requested. No firmware was changed.
- The two 10 kΩ pull-ups R26 and R13 feed the 120 kΩ and 240 kΩ branches. Ignoring feedback and leakage, a released output at a 5 V supply gives about 3.24 V at the GPIO and draws 13.5 µA. This is a nominal estimate. Check actual voltages and switching thresholds over supply extremes, with the VCU powered and unpowered.
- R282 and R285 are close to the BSPD taps so removing them isolates the long branches. The links feed approximately 162 and 147 mm of trace before the dividers. The divided branches total 13.51 and 18.59 mm of copper respectively. Portions on B.Cu cross power regions and gaps. [Reference coverage](vcu-return-check.csv) identifies the exposure. Check both channels for false transitions during switching and verify independent BSPD operation with and without the links. Remove both links after bring-up and ignore the readings. Neither signal is a safety interlock.
- Existing fabrication, power and harness holds in the [main review](README.md) still apply. The earlier power analysis is historical. No new load qualification or bench testing was performed.

## Merge and verification

The compatible upstream sourcing changes cover C578–C582, U202, R582–R584 and R586. Existing matching part numbers were retained. Local sourcing takes precedence for changed packages, values and circuits, including the 0805 conversions, Q250–Q253 MOSFETs and revised ADC networks. C264, C266, C267, C682 and C683 retain their existing local selections where both branches independently specified parts. Validate substitutions against the installed package before ordering.

Both project exports agreed on 545 components and 1,615 numbered schematic pins. Only the two formerly unused GPIOs changed among existing pins. The [comparison with the routed parent](integration.json) checks every previous placement, physical pad and track or via by identity. All 6,302 previous copper objects retain their identities and positions. The USB supply via is the only diameter change. The VCU update adds 102 outer-layer segments and 22 through vias. All 36 zones were refilled. The [independent rebuild](replay.json) reproduces the component, copper, pad and connection records.

| Check | Main project | Strict review |
|---|---:|---:|
| DRC errors / opens | 0 / 0 | 0 / 0 |
| Board warnings | 3 | 43 |
| Schematic parity errors | 0 | 0 |
| Footprint filter warnings | 0 | 29 |
| ERC errors / warnings | 0 / 131 | 0 / 131 |

[Main DRC](original-project-drc.json) and [review DRC](reopened-drc.json) differ because the original profile ignores five checks. The strict profile has no ignored checks. ERC findings match the previous baseline item for item. The [reset guard](reset_guard.txt) passed all 2,220 fault sequences.
