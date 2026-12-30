# Relay pickup interlock

[Relay sheet](../ECU_Sheets/Relay.kicad_sch) · [Drawing](relay-pickup.png) · [Logic and netlist check](reset_guard_test.py)

**Status — schematic and logic checks only.** The interlock controls the initial coil feed. K104–K107 still use pins 2–3 for self-hold and 4–5 for the shutdown chain. Q101, Q109, Q110 and Q111 still interrupt their respective coils directly. The added logic has no path to override those sinks.

## Sequence

1. U101 ([LM2901B](https://www.ti.com/lit/ds/symlink/lm339.pdf)) checks the four actual coil gate voltages. R133–140 divide each by 11. R141/142 set 0.359 V nominal, equivalent to 3.95 V at a gate. The open collectors share ALL_OK. Any low inhibits reset. Each new 242 kΩ tap loads its original divider. For ideal 14 V drives the 12 kΩ pairs now deliver 6.83 V and the 10 kΩ pairs 6.86 V. Check actual BSPD, BMS, precharge and IMD levels, including open wires, over supply and temperature.
2. U103 ([TPS3808G33](https://www.ti.com/lit/ds/symlink/tps3808.pdf)) supervises the 3.3 V rail and ALL_OK via MR. R145 selects 180–420 ms of continuous health before READY rises. An observed trip clears U105A asynchronously. The delay exceeds the full reset window.
3. J102.1 reaches both the existing PE8 filter and R143/C102 into the [U102 Schmitt inverter](https://www.ti.com/lit/ds/symlink/sn74lvc1g14.pdf). The press RC is nominally 3.3 ms. A rising PRESS clocks U105A and starts U104. A button held across startup or a detected fault must be released and pressed again after READY.
4. [U104 LTC6993-1](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6993-6993-1-6993-2-6993-3-6993-4.pdf) is rising-edge, non-retriggerable. R149/R150 give DIVCODE 5. R148 sets 32768 × 121/50 µs = 79.30 ms from PRESS. A ±3% timer screen with ±1% RSET and 100 ppm/K over 65 K gives 75.65–83.04 ms. Qualify the actual parts and temperature limits. Do not substitute the retriggerable -2.
5. [U106](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf) computes GATE_OK = ARMED AND WINDOW. This enables Q113/Q112 and releases the asynchronous clear on [U105B](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf). Only a fresh rising PE7 edge during GATE_OK can set PICKUP through R122/Q104/Q103. ARMED can remain high between presses while healthy. WINDOW expires independently. Both controls drop on expiry or detected fault. Q112 blocks a lone Q103 drain-source short outside the allowed window. Neither switch detects welded relay contacts.
6. Keep PE7 low at boot, while inhibited, and while USB powers an otherwise inactive vehicle. Use the [reference helper](manual_reset.h) with valid permits and fresh release, then issue the rising edge approximately 20 ms after the press. The remaining pickup time is nominally about 59 ms for a 20 ms delay from PRESS. An early PE7 falling edge does **not** cancel an accepted request. The physical fault inputs and timer do that. Verify relative timing at TP103 and TP106. No retries on a held input.

## Fixture acceptance before vehicle use

Keep traction power physically isolated. Use a current-limited GLV fixture, actual relays and a low-energy continuity monitor on each shutdown contact. Use TP109 for GLV ground. TP108 is a vehicle rail signal. Verify probe ratings and grounding.

| Exercise | Required observation |
|---|---|
| Power-up, USB first, brownout, MCU reset, J102 held and PE7 pinned high before a press | No unintended contact closure. TP102 becomes high only after continuous health. |
| Fresh press with all gates healthy and PE7 initially low | TP103 rises, TP104 shows one window, TP105 enables the series switch. TP106 rising inside that window sets TP107. TP108 supplies the coils. Verify self-hold after the pulse ends. |
| Hold J102 and PE7 high, then repeatedly toggle PE7 | No extension or later pickup. Verify actual coil current as the isolated TP108 bus can float when off. |
| Remove each permission individually before pickup, during pickup and after self-hold. Restore it with the inputs held. | TP101 and TP102 fall. TP105 and TP107 clear. The affected contact must open and remain open until a new local action. Sweep short fault durations and record minimum reliable opening, release delay and bounce. |
| Repeat at supply and temperature extremes and with one series switch simulated short at a time on the isolated fixture | No pickup outside the allowed window. Verify coil voltage under load, rail transients and switch gate stress. |

**Open issues.** This circuit cannot force a self-hold contact to release if a trip is shorter than mechanical dropout with flyback suppression. If the shortest real trip fails the fixture test, extend or latch that channel’s interruption independently before vehicle use. A new J102 wire short can mimic a press. The design assumes a normally open local switch outside driver reach. Normal startup, precharge permission availability before pickup, independent fault indication and actual contact feedback need vehicle-level verification. There is no automatic startup bypass. Review EV.8.1–2 and EV.10.1 in the [team rules](../../../../FSAE_Rules_2027_V1.pdf).

## Reproduce from the motherboard directory

```sh
work=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o "$work/board.xml" Motherboard.kicad_sch
python3 reports/reset_guard_test.py "$work/board.xml"
kicad-cli sch erc --format json -o "$work/erc.json" Motherboard.kicad_sch
cc -std=c11 -Wall -Wextra -Werror reports/manual_reset_test.c -o "$work/button"
"$work/button"
```

The model checks wiring and sweeps ideal digital events. It assumes the supervisor has recognized a fault and gives clear priority at simultaneous edges. Propagation, recovery/setup margins, threshold chatter, component failures, latch behavior during partial power, and relay dynamics remain bench checks. The pre-change relay inventory is historical. Source the new logic by exact MPN and verify passive ratings in the updated schematic.
