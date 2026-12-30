# Relay and BSPD copper review

Measured in `Motherboard.kicad_pcb`. The JSON record includes the matching board hash, final item IDs, pad coordinates, and physical connectivity checks. Rerun `reports/layout/scripts/relay_bspd_report.py` with KiCad Python after the last fill.

The source maps [bspd.json](bspd.json) and [relay.json](relay.json) retain all original via and track IDs, pad geometry, terminal mappings, local transforms, reasons for rejecting branches and graph adjacency. Coordinates in those files use the source reference frame until the listed transform. Intermediate cell DRC reports cover cropped subcircuits before the motherboard routing pass. The ten local-library warnings in the cropped BSPD fixture concern the nine probe pads and U9, since the crop has no local library table. The full project reports govern acceptance.

Lengths below are millimetres of centerline. The through row counts vias. Eligibility requires a retained anchored branch in the isolated cell, checked with the destination lands and the project rules. Untouched and adjusted columns match copper geometry, destination net and layer in the integrated board. An endpoint change up to 0.011 mm or a width change counts as adjusted. Larger moves and splits lose credit. New column covers only additions in these cell scripts. Later routing belongs to the integrated board ledger. No zone area or via depth is counted.

## Hardware BSPD

The cell origin is (91, 6) mm. The final placement contains 79 rigid donor positions, 0 locally adjusted positions and 12 new positions. Another 0 moved after the cell was built.

| Layer | Source | Eligible | Untouched | Adjusted | New in cell |
|---|---:|---:|---:|---:|---:|
| F.Cu | 684.22 | 653.23 | 653.23 | 0.00 | 23.43 |
| In2.Cu | 13.88 | 13.88 | 13.88 | 0.00 | 76.14 |
| B.Cu | 373.43 | 341.48 | 328.16 | 13.32 | 0.00 |
| through | 97 | 86 | 86 | 0 | 1 |

The layout omits the standalone mounts and J1. The regulator feeds and comparator reference spine replace the old local fills. R9.1 takes LEM_5V through new routing, with the original 5V_REF spur removed. TP4 takes LEM_CH1. The destination uses R9 24 kΩ, R18 270 kΩ, R20 11.3 kΩ and R22 51.1 kΩ. The 1.75 V brake requirement, timing, offsets, common sensor failures and latch behavior require physical validation. Check R9.1 against J304.3 at loaded supply and verify the CH1 return against J304.4. Probe both channels independently.

## Relay and reset guard

The cell origin is (150, 5) mm. The final placement contains 24 rigid donor positions, 14 locally adjusted positions and 50 new positions. Another 0 moved after the cell was built.

| Layer | Source | Eligible | Untouched | Adjusted | New in cell |
|---|---:|---:|---:|---:|---:|
| F.Cu | 796.60 | 301.90 | 301.90 | 0.00 | 0.00 |
| B.Cu | 513.20 | 212.42 | 212.42 | 0.00 | 0.00 |
| through | 81 | 15 | 15 | 0 | 0 |

K6 → K5 → K4 → K7 becomes K106 → K105 → K104 → K107. The source pad drill records differ by 0.000001 mm at the relays. The destination library supplies each actual land and drill. The four local low-side drivers are Q101, Q109, Q110 and Q111, respectively. D101, D103, D106 and D110 clamp the coils. The bus diodes are D102, D104, D105 and D111. The reset guard replaces the donor controller. Q103.3 now feeds Q112.2, and only Q112.3 feeds the common pickup bus. R13 maps to R114 and R16 to R113 by the gate-drive and bleed paths. All sixteen mapped 0603 resistors use their live 0805 lands. R130 is placed separately near J301.34.

## Physical checks

KiCad connectivity groups all baseline terminals together on 98 of 98 multi-pin nets touching either cell, J304, J102, R130, R132 or shutdown signals. The common GND, +3.3 V and LV_12V planes are evaluated in the integrated DRC. See [retention.json](retention.json) for exact pad groups.

Check the shutdown path from F409.2 through K106.4, K106.5 → K105.4, K105.5 → K104.4, K104.5 → K107.4, and K107.5 → J301.53. The three internal contact spans should preserve the donor geometry. Prove each interruption and pickup with traction isolated. Measure pickup and hold voltages, release from each fault, held reset, broken conductors, power loss, stuck inputs, firmware timing, and no automatic restart. Validate return paths and threshold drift with the motor loads switching.
