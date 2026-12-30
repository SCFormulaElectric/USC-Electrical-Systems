# Motherboard copper and placement reuse

The integrated four-layer board retains **1,802.52 mm of unique donor routing and 106 donor vias**. This represents 99.93% of the electrically eligible local routing and 32.2% of all donor track length. The board contains 14,890.94 mm of track and 1,021 through vias. The [board verification](verification.json), [BSPD and relay ledger](donor-checks/retention.json) and [VCU ledger](vcu-retention.json) agree on SHA-256 `7b4cce163d6fd533a192444c3069f6cd204cb2b55dbebc61fa96ea05f6f45908`. Each credited board UUID occurs once.

## Placement

| Circuit | Source footprints | Unique sources reused | Rigid destinations | Adjusted destinations | New positions | Total destinations |
|---|---:|---:|---:|---:|---:|---:|
| BSPD | 86 | 79 | 79 | 0 | 12 | 91 |
| Relay and reset | 76 | 38 | 24 | 14 | 50 | 88 |
| DDAQ-derived cells | 235 | 82 | 39 | 49 | 128 | 216 |
| Other motherboard functions | — | — | 0 | 0 | 143 | 143 |
| **Total** | **397** | **199** | **142** | **63** | **333** | **538** |

The 205 donor-derived destinations include six repeated regulator positions from DDAQ U2, U6, C3, C10, R21 and R34. The count of unique sources removes the second instance. A rigid placement preserves the transformed origin and rotation. Each destination uses the live schematic’s own pads, fields, identity and package.

## Copper by donor

Track values are centerline millimetres. Via rows count holes. Eligibility requires an anchored branch compatible with the new pads, mapped nets, reference layers and local rules. Unchanged and modified counts come from matching the final board to transformed geometry. The matching tolerance is 0.011 mm per endpoint. A small displacement or a trace width change counts as modified. Larger moves, splits and replacements receive no donor credit. Fills and via depth contribute no track length.

| Source | Layer | Total source | Eligible | Unchanged | Modified | Unique retained | Repeated | New inside cell |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| BSPD | F.Cu | 684.22 | 653.23 | 653.23 | 0.00 | 653.23 | 0.00 | 23.43 |
| BSPD | In2.Cu | 13.88 | 13.88 | 13.88 | 0.00 | 13.88 | 0.00 | 76.14 |
| BSPD | B.Cu | 373.43 | 341.48 | 328.16 | 13.32 | 341.48 | 0.00 | 0.00 |
| BSPD | Vias | 97 | 86 | 86 | 0 | 86 | 0 | 1 |
| Relay | F.Cu | 796.60 | 301.90 | 301.90 | 0.00 | 301.90 | 0.00 | 0.00 |
| Relay | B.Cu | 513.20 | 212.42 | 212.42 | 0.00 | 212.42 | 0.00 | 0.00 |
| Relay | Vias | 81 | 15 | 15 | 0 | 15 | 0 | 0 |
| DDAQ | F.Cu | 1658.75 | 280.87 | 242.87 | 36.75 | 279.62 | 4.68 | 561.61 |
| DDAQ | In2.Cu | 1035.90 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| DDAQ | In3.Cu | 10.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| DDAQ | B.Cu | 503.60 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 98.05 |
| DDAQ | Vias | 459 | 5 | 5 | 0 | 5 | 0 | 34 |
| **All tracks** | **mm** | 5589.63 | 1803.77 | 1752.46 | 50.06 | 1802.52 | 4.68 | 759.23 |
| **All vias** | **count** | 637 | 106 | 106 | 0 | 106 | 0 | 35 |

DDAQ contributed 279.62 mm of 280.87 mm eligible. A 1.25 mm front ground segment at x = 29.6775 mm, y = 73.00–74.25 mm lost its individual match during integration. Four repeated feedback segments total 4.68 mm. The repeated geometry appears in the board total exactly once in addition to the first credited copy.

## Integrated reconciliation

| Layer | Unique donor | Repeated | New inside cells | Other integration | Total new | Board total |
|---|---:|---:|---:|---:|---:|---:|
| F.Cu | 1234.75 | 4.68 | 585.04 | 6458.83 | 7043.87 | 8283.30 |
| In1.Cu | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| In2.Cu | 13.88 | 0.00 | 76.14 | 133.19 | 209.32 | 223.21 |
| B.Cu | 553.89 | 0.00 | 98.05 | 5732.49 | 5830.54 | 6384.43 |
| Total | 1802.52 | 4.68 | 759.23 | 12324.51 | 13083.73 | 14890.94 |
| Vias | 106 | 0 | 35 | 880 | 915 | 1021 |

The board has 5,281 track segments and 36 zones. In1.Cu is a poured reference. Its zero routed length excludes the plane area. Other integration is the board total less all matched cell items, including the repeated template. It covers power distribution, remaining connections, replacements and repairs. Total new combines this remainder and new cell geometry. Values were calculated before rounding.

## Reuse decisions

- **BSPD** retained the comparator, reference, timing and fault networks. Standalone mounts, the old interface and obsolete reference connections were omitted. The revised LEM supply and threshold network follow the live schematic.
- **Relay** retained the four relay centers, verified coil and clamp paths, and contact links in the K106 → K105 → K104 → K107 sequence. The new reset guard and pickup circuit replace the donor controller. [Circuit-level review and maps](donor-checks/retention.md) document both blocks.
- **DDAQ** retained the MCU, oscillator, USB entry, local regulator blocks and transceiver branches. Its former ADC, SD, obsolete GPIO connections, plane-dependent bottom paths and all 224 internal segments were rejected. The 68 traces originally at 0.15 mm did not transfer. [VCU verification](VCU.md) covers the 100 MCU pins, thermal holds, regional return planes and impedance estimates.
