# Motherboard 2027 · Debug LEDs

[Shutdown and fuse drawing](indicators.png) · [VCU drawing](vcu.png) · [LED circuit BOM](debug-led-bom.tsv) · [Firmware helper](debug_leds.h)

The 32 indicators use one color per function. The linked BOM covers all LED circuits, including the original indicators. It supersedes the LED entries in the earlier sourcing review.

| Color | Function | References | Legends in order |
|---|---|---|---|
| [Green](https://jlcpcb.com/partdetail/C2297) | Local power | D402, D508, D751–D756 | 12V, 3V3, 5V CAN, ADC 3V3, PED 1, PED 2, USB, SD PWR |
| [White](https://jlcpcb.com/partdetail/C34499) | F401–F408 outputs | D701–D708 | BRK1, BRK2, XCVR, MOTEC, DDAQ, ACCUM, ROLL, INV |
| [Blue](https://jlcpcb.com/partdetail/C2293) | Shutdown path | D709–D714 | SDC IN, RELAYS, HVIL, ROLL, FRONT, ACCUM |
| [Orange](https://jlcpcb.com/partdetail/C110371) | Relay coil voltage | D113–D116 | BSPD, IMD, BMS, PRE |
| Red | Hardware faults | D6, D761–D763 | BSPD FLT, IMD FLT, BMS FLT, PRE FLT |
| [Yellow](https://jlcpcb.com/partdetail/C2296) | Programmable | D530, D532 | CAN, HEART |

D402 shows the common 12 V supply. If the BSPD or VCU is unresponsive, check VP after F1 and D1 or VIN_PROT after F201 and Q502 separately. PA0 monitors V7. The pedal outputs have independent regulators. ADC 3V3 and switched SD power can disappear while the MCU still runs.

R402 is 10 kΩ to limit standby current on 12 V. R561 is 1 kΩ to match the other green 3.3 V indicators. Check visibility at minimum rail voltage, particularly for green on 3.3 V. The white indicators use a single 10 kΩ resistor each.

## Reading the shutdown circuit

Read D709–D714 in order. If **ROLL** is lit and **FRONT** is dark, inspect the front loop between J301.13 and J301.14. If **SDC IN** is lit and **RELAYS** is dark, check the four coil indicators and then the contacts. A lit LED only shows that some voltage is present. Leakage and backfeed can light an LED. Check voltage under load before drawing conclusions.

| LED | Legend | Tap |
|---|---|---|
| D709 | SDC IN | F409 output, before K106 |
| D710 | RELAYS | After K106, K105, K104 and K107, J301.53 |
| D711 | HVIL | J301.54 to 48 |
| D712 | ROLL | J301.49 to 13 |
| D713 | FRONT | J301.14 to J302.1 |
| D714 | ACCUM | J302.2 to J301.39 and 60 |

Each blue branch has two 4.7 kΩ resistors, a series 1N4148WS and an LED to GLV ground. Keep the first resistor at each tap and route the six sense traces separately. Leave the fused and shutdown banks visually distinct, especially the repeated ROLL and ACCUM legends.

## Hardware faults

D6 also lights during startup inhibit. D761 uses the vehicle 5 V rail and Q750 turns it on when IMD_FLT is high. Q751 and Q752 turn on D762 and D763 from 3.3 V when BMS_FLT_N and PRECHARGE_FLT_N are low. These are live indications. Interpret them only with vehicle power and valid upstream signals. R764–R766 isolate the MOSFET gates from the existing monitor nodes. No LED taps the raw fault lines, CAN wires or REF_5V directly.

## Programmable indicators

Configure only PE0 and PE2 as low-speed, active-high push-pull outputs. Preload both low. PE1 and PE3–PE6 are unused. The [helper](debug_leds.h) defaults to a shared 75 ms activity pulse on PE0 and a 1 Hz main-loop heartbeat on PE2. Repeated frames can hold CAN on. Use the controller logs to identify the bus.

Call from the main loop with events received since the last call. Use a synchronized handoff if interrupts record the events.

```c
static DebugLeds indicators;
uint32_t mask = debug_leds_tick(&indicators, now_ms, can1_rx || can2_rx);
GPIOE->BSRR = debug_leds_bsrr(mask);
```

The [host tests](debug_leds_test.c) cover retriggering, heartbeat timing, clock wrap and all 65,536 port masks. This is a reference helper for firmware integration.

## Bench checks before vehicle use

Mark the cathodes. D530 uses cathode pad 2. All other indicators use cathode pad 1. Check brightness, color separation and polarity on the assembled board.

With traction power isolated and a current-limited GLV fixture, check USB alone and vehicle power separately. Check the pedal supplies under load and verify each fault polarity. Open each simulated shutdown segment in sequence and measure downstream voltage and relay release. Verify loss of ground, possible external backfeeds and branch faults with the actual harness. Board LEDs cannot establish contact position or absence of hazardous voltage.
