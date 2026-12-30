# Motherboard 2027 • Relay sheet after revision

**Relay pickup revision, KiCad 10.** The revised IMD, BMS and precharge dividers produce about 7 V at a 14 V input. The 14 V check comes from the design notes. Confirm the actual rail range and transients before energizing the vehicle.

## Gate drive

| Devices | Implemented circuit | Calculated DC drive |
|---|---|---|
| Q101 BSPD | R105 and R108 remain 12 kΩ. R105 now reaches the BSPD output through BSPD_PERMIT. | About 6.83 V for a 14 V permit with R133/R134 fitted |
| Q109 IMD | Restored source ground. R117 and R118 are each 12 kΩ. R130 pulls raw OKHS down to ground at the receiver. | About 6.83 V for 14 V at J301.34 with R135/R136 fitted |
| Q110 BMS and Q111 precharge | R107 and R113 changed to 10 kΩ. R109 and R114 are 10 kΩ. | About 6.86 V with a 14 V drive and monitor taps fitted |
| Q107 and Q108 | R128 and R129 each pull the gate up to its source through 10 kΩ. A sinking remote driver enables the channel. | About −14 V when pulled low and approximately −0.19 V when released into the VCU monitor at 14 V. Sink current is 1.4 mA at 14 V. |
| Q104 and Q103 | U105.9 drives R122. Q112 adds a second series cutoff controlled through Q113. | Check both high-side gates relative to their sources during pickup. |

The added gate monitors load each divider with 242 kΩ nominal. Absolute gate limits are ±12 V for the [AO3400A](https://www.aosmd.com/res/data_sheets/AO3400A.pdf) and ±20 V for the [AO3407A](https://www.aosmd.com/res/data_sheets/AO3407A.pdf). The four PMOS instances now use the standard G/S/D symbol and the AO3407A part data. Validate surge protection separately.

## Reset and IMD integration

- **Reset_Latch** from U201 PE7 (pin 38) clocks U105.11. A rising edge is accepted only inside a [qualified J102 window](relay-pickup.md). Keep PE7 low during startup and faults. See the [revised drawing](relay-pickup.png).
- **Reset_Button_N** is PE8, U201 pin 39. Connect a normally open, momentary dry contact to [J102, Molex 43045-0212](https://www.molex.com/en-us/products/part-detail/43045-0212). Pin 1 is the signal. Pin 2 is GLV ground. The switch closes to ground, with no external supply. The mating two-circuit housing is [43025-0200](https://www.molex.com/en-us/products/part-detail/0430250200). J102 is the only reset button connector. J301 pins 62–64 carry Current_CH1, AUX_AN1 and AUX_AN2.
- **Input circuit.** R131 pulls up to 3.3 V through 2.2 kΩ, giving about 1.5 mA through a closed switch. R132 (10 kΩ) and C101 (100 nF) filter the GPIO input. Nominal time constants are 1.0 ms on press and 1.22 ms on release before accounting for the added R143/C102 branch. Measure both filtered edges with the switch installed. Place D117 next to J102 with a short ground path and C101 near the receiving input. Configure PE8 as a digital input with no internal pull. Verify the actual harness under electrical noise. A short to ground can look like a valid press.
- **Firmware integration remains open.** Use the [reference helper](manual_reset.h) with verified, fresh permits. The 20 ms debounce must place the PE7 rising edge inside the 79.3 ms nominal window. The timer and physical fault inputs bound the actual pickup. Test the complete [fixture sequence](relay-pickup.md) with traction isolated.
- **OKHS** reaches J301.34, R117.2, R130.2 and VCU R250.1. Place [R130, 2.2 kΩ 1 W, 2512](https://jlcpcb.com/partdetail/C421608) close to J301 on the eventual PCB. Reference GLV ground to iso175 terminal 31. The [Bender manual, pages 25 and 34](https://www.bender.de/fileadmin/content/Products/m/e/iso175_D00415_M_XXEN.pdf) recommends 2.2 kΩ with at least 1 W rating. R130 dissipates about 89 mW at 14 V. At 14 V the approximately 23.43 kΩ loaded gate divider, R130 and the 720 kΩ VCU monitor divider draw about 6.98 mA combined. Verify levels with the actual harness and check for an existing pull-down.
- **BMS and precharge** must sink while healthy and release on fault, disconnection and power loss. Verify upstream polarity, open-state voltage tolerance and continuity. The earlier sibling HVBP export showed Q7 on PRECHARGE_FAULT and J6.4 on Precharge_Fault as separate nets. That project was outside this edit.

## Verification and assembly

The [VCU rebuild](vcu-integration.md) preserved the relay connections and removed the legacy header. The Relay sheet has 21 warnings from unspecified pin types. Before vehicle use, bench-test each fault, broken signal, lost supply, held reset and manual restart with traction power isolated.

The [historical inventory CSV](relay-inventory.csv) predates the pickup interlock and maps the 48 fitted positions to the earlier 24 December stock snapshot. Red 0805 LEDs remain candidates. Check relay pin mapping, LED brightness, final placement and current stock before assembly.
