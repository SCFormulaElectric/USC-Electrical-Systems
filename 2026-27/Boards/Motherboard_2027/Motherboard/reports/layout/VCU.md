# VCU, differential links and DDAQ reuse

Board SHA-256 `7b4cce163d6fd533a192444c3069f6cd204cb2b55dbebc61fa96ea05f6f45908`. This audit uses the actual KiCad geometry and filled copper. All 100 U201 lands match the baseline assignments. KiCad connectivity was queried across 148 nets that have multiple physical lands and touch the controller cells or J301/J302. All are connected. Exact reached groups are in [vcu-retention.json](vcu-retention.json). The full-board ERC, DRC and parity reports govern acceptance.

## Placement and retention

The six local cells have 39 rigid donor placements, 49 donor placements adjusted for package or interface changes, 128 new placements and 0 moved during integration. These counts describe the destinations. U2 supplies two independent templates. [The source mapping](ddaq-map.json) records library, value, source and target pad numbers, transformed orientation, land geometry, drill, source and destination net, translation and disposition. A rigid coordinate can carry a different destination land. The imported motherboard supplies the actual package in every case.

| Source layer | Total | Eligible | Unchanged | Modified | Repeated template | New inside cells |
|---|---:|---:|---:|---:|---:|---:|
| F.Cu | 1658.75 | 280.87 | 242.87 | 36.75 | 4.68 | 561.61 |
| In2.Cu | 1035.90 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| In3.Cu | 10.05 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| B.Cu | 503.60 | 0.00 | 0.00 | 0.00 | 0.00 | 98.05 |
| through | 459 | 5 | 5 | 0 | 0 | 34 |

Values are centerline millimetres except the through row, which counts vias. Eligibility requires an electrically supported branch that survived the local pad-contact, clearance and pruning checks. Retained credit requires the same destination net and layer and endpoints within 0.011 mm of their transformed positions. Resize or small displacement counts as modified. Major moves, deletions and splits lose credit. The repeated-template column is excluded from donor totals. New copper here covers hand routing in the six cell definitions only. Whole-board automation, zones and repairs are separate.

The [source copper graph](ddaq-copper.json) covers all 1,341 donor segments and 459 through vias, including physical same-net neighbors, land intersections and zone contact samples. Vias on the centers of solder lands and routes dependent on the removed plane system were cut. All 217 In2 and seven In3 segments were checked. The six-layer signal layers have no direct four-layer equivalent. All 114 bottom source segments lost their reference or their endpoint geometry. None of the 68 original 0.15 mm segments survived. Seven of those were internal and 61 were on top. The original pours, ground stitching, SD card, external ADC and extra trackers were omitted.

U201, X201, J207 and U223 retain the 90° rotated DDAQ group. SWD moved to the left edge. C512/C513 and multiple bypass parts use the larger live lands. The donor 3.3 V connections were cut from U201.6, .36 and .37. Those lands now receive RTC_BAT and the two filtered VDDA connections. U201.39, .52 and .53 carry Reset_Button_N, FAN_EN and PUMP_PWM_CTRL. The analog clamps and dividers feed the internal ADC. Verify each channel against its sensor, especially the shared brake input and isolated telemetry path for LEM_CH2. Confirm U202 axis orientation in firmware. The U202 0.5 mm pitch and 0.35 mm lands leave 0.15 mm between adjacent pad edges. Review the local LGA land-pair clearance rule, stencil registration and solder mask with the assembler.

## Adjacent planes

[Reference coverage](vcu-return-check.csv) samples actual fills at ≤0.10 mm intervals under each segment center. [Exceptions](vcu-return-gaps.csv) give the first and last uncovered samples per segment, including normal pad and via antipads. This detects missing reference beneath the centerline. Inspection of the full return width and transition stitching is still needed. In2 routes are outside this two-face screen. The length totals count all branches and are unsuitable as pair skew measurements.

| Signal | Face | Total mm | GND mm | 3.3 V mm | LV12 mm | No fill mm |
|---|---|---:|---:|---:|---:|---:|
| /CAN1_H | F.Cu | 139.69 | 128.36 | 0.00 | 0.00 | 11.33 |
| /CAN1_L | B.Cu | 29.09 | 23.46 | 0.00 | 0.00 | 5.62 |
| /CAN1_L | F.Cu | 126.12 | 116.99 | 0.00 | 0.00 | 9.14 |
| /CAN2_H | F.Cu | 18.87 | 17.60 | 0.00 | 0.00 | 1.27 |
| /CAN2_L | F.Cu | 26.49 | 25.20 | 0.00 | 0.00 | 1.29 |
| /SWCLK | B.Cu | 31.84 | 26.78 | 2.58 | 0.00 | 2.49 |
| /SWCLK | F.Cu | 1.62 | 1.10 | 0.00 | 0.00 | 0.51 |
| /SWDIO | B.Cu | 30.62 | 25.89 | 2.06 | 0.00 | 2.67 |
| /SWDIO | F.Cu | 2.44 | 1.87 | 0.00 | 0.00 | 0.57 |
| /USB_DM | F.Cu | 33.42 | 33.42 | 0.00 | 0.00 | 0.00 |
| /USB_DP | F.Cu | 32.71 | 32.71 | 0.00 | 0.00 | 0.00 |
| /VCU/C2H_PHY | F.Cu | 16.33 | 16.33 | 0.00 | 0.00 | 0.00 |
| /VCU/C2L_PHY | F.Cu | 16.50 | 16.50 | 0.00 | 0.00 | 0.00 |
| /VCU/FB3 | F.Cu | 4.30 | 4.30 | 0.00 | 0.00 | 0.00 |
| /VCU/FB5 | F.Cu | 4.68 | 4.68 | 0.00 | 0.00 | 0.00 |
| /VCU/HSE_IN | F.Cu | 8.61 | 8.61 | 0.00 | 0.00 | 0.00 |
| /VCU/HSE_OUT | F.Cu | 8.38 | 8.38 | 0.00 | 0.00 | 0.00 |
| /VCU/IMU_CS | B.Cu | 1.27 | 0.00 | 0.00 | 0.00 | 1.27 |
| /VCU/IMU_CS | F.Cu | 15.97 | 14.19 | 0.00 | 0.00 | 1.77 |
| /VCU/IMU_MISO | B.Cu | 4.81 | 0.00 | 3.63 | 0.00 | 1.18 |
| /VCU/IMU_MISO | F.Cu | 2.10 | 0.90 | 0.00 | 0.00 | 1.20 |
| /VCU/IMU_MOSI | B.Cu | 4.10 | 0.00 | 2.93 | 0.00 | 1.17 |
| /VCU/IMU_MOSI | F.Cu | 7.76 | 6.47 | 0.00 | 0.00 | 1.29 |
| /VCU/IMU_SCK | B.Cu | 9.76 | 0.00 | 8.57 | 0.00 | 1.19 |
| /VCU/IMU_SCK | F.Cu | 1.42 | 0.20 | 0.00 | 0.00 | 1.22 |
| /VCU/LOGIC_FB | F.Cu | 4.68 | 4.68 | 0.00 | 0.00 | 0.00 |
| /VCU/LOGIC_SW | F.Cu | 5.96 | 5.96 | 0.00 | 0.00 | 0.00 |
| /VCU/SW3 | F.Cu | 6.05 | 6.05 | 0.00 | 0.00 | 0.00 |
| /VCU/SW5 | F.Cu | 5.96 | 5.96 | 0.00 | 0.00 | 0.00 |

## Differential geometry

The USB pair runs from the receptacle through U223 to the MCU on F.Cu. The two lines have equal nominal centerline geometry between U223 and the U201 pad tapers, with 0.32 mm width and 0.20 mm edge gap along the coupled trunk. The type-C reversible contact fanout, TVS leads and MCU pad exits use narrower local sections. J206 remains a top-inserted debug connector. Check SWD at the intended debug clock and cable length.

The CAN1 J302 trunk uses 0.22 mm width and 0.40 mm nominal gap. The four J301 contact pairs, the separation around the connector hardware, open jumpers and two back-layer sections on CAN1_L interrupt uniform coupling. CAN2 uses 0.22 mm width with local spacing determined by L506, D519 and connector geometry. Its short path has little uniform coupled length. Check the installed harness topology, total stubs, rise time, bit rate, shield bonds R301/R302 and actual end-node termination. D501 and D519 protect the board adjacent to J301. J302 shares the CAN1 entry network and has no second local TVS. Keep JP501 and JP502 open unless this ECU is a bus endpoint. Bridge both sides of the selected jumper at an endpoint. Test the complete networks for reflections, common mode current, ESD and transceiver faults.

The [2D screen](vcu-impedance.csv) assumes rectangular 35 µm copper on 0.2104 mm 7628, Dk 4.4, with a continuous ground reference. The 10 µm KiCad mask modeled at Dk 3.8 gives **87.48 Ω USB and 115.86 Ω CAN**. A conformal 15 µm mask gives 86.52 and 114.67 Ω. The no-mask case gives 89.74 and 118.78 Ω on the coarser grid. With 15 µm mask and a 20 µm total width reduction at fixed pitch, the prediction is 90.62 and 119.86 Ω. The opposite width sensitivity case predicts 82.25 and 109.59 Ω. Changing only the substrate height by ±10% gives 83.08–89.20 and 109.82–118.59 Ω. These sensitivity cases do not define manufacturing tolerances.

The script solves the electrostatic odd mode with ±1 V traces and a grounded plane. It exploits symmetry, solves both dielectric-loaded and air cases and evaluates 2 / (c √(Cair Cloaded)) using per-trace capacitance. Halving the fine grid from 5 to 2.5 µm changes either nominal estimate by less than 0.16 Ω. The model omits etch taper, thickness variability, weave, roughness, adjacent tracks, via fields and connector discontinuities. Obtain the fabricator’s field-solved widths, coupon and impedance tolerance before manufacturing. Compare the [JLC four-layer cross-section](https://jlcpcb.com/features/4-layer-pcb), [material assumptions](https://jlcpcb.com/blog/pcb-simulation-manufacturing), [odd-mode theory](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electronics/Microwave_and_RF_Design_II_-_Transmission_Lines_%28Steer%29/05%3A_Coupled_Lines_and_Applications/5.05%3A_Symmetric_Coupled_Transmission_Lines) and [capacitance method](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electronics/Microwave_and_RF_Design_II_-_Transmission_Lines_%28Steer%29/03%3A_Planar_Transmission_Lines/3.05%3A_Microstrip_Transmission_Lines).

## Regulator review and release holds

- **U509, vehicle preregulator.** F201, D520, Q502 and D509 reuse the DDAQ input block. U509, C595–C597, C601–C607 and L507 retain the local relationships. C599 bypasses VCC, C600 closes the bootstrap loop, and R588/R589 sense the 7 V output away from SW3. Verify the actual orderable device against the stale datasheet field. [TI LMR33630 §10.1–10.1.1](https://www.ti.com/lit/ds/symlink/lmr33630.pdf#page=33) recommends a 4 × 3 thermal array below the exposed pad and heavier copper. Six plated vias at the pad perimeter avoid drilling through exposed solder. Require thermal and assembly validation, including EP9 wetting, or authorize a filled and capped via-in-pad process and revise the thermal land. Check the input loop from the actual vehicle source and probe ripple at U509.2 relative to .1.
- **U502, 5 V vehicle supply.** The separate R559/R560 divider sets enable. C610 and C611 share short local VIN and ground copper. C503 spans BST5 and SW5. L502 feeds C266 and C267 on the same face. The sense trace returns independently to R534/R521 from the output side.
- **U503, 3.3 V logic supply.** D542 and D543 steer vehicle 5 V or USB into C681. The OR input drives both VIN and EN. C680 closes the bootstrap loop. L503 feeds C682/C683, with a separate sense return to R686/R687. Confirm worst-case Schottky drop, USB current, startup, dropout and backfeed for each source and during handover.
- **TPS563300 limitations.** [TI §8.5](https://www.ti.com/lit/ds/symlink/tps563300.pdf#page=31) recommends local 100 nF VIN bypassing in addition to bulk input capacitance, heavy copper and more than 10 mil on bootstrap and feedback routes. U502 and U503 have the live 10 µF input capacitors. The separate 100 nF parts there serve the bootstrap circuits. The regulator feedback necks include 0.20 mm sections, the BST traces are 0.25 mm and the proposed external copper is 1 oz. Verify transient performance, thermals and emissions. Review any additional bypass parts through schematic approval. Confirm L502/L503 are the intended 6.5 µH components despite the 120ML footprint name.
- **Tracking regulators.** U512 and U513 reuse distinct U12/U13 channels. Preserve the individual series RC branches and common TRK_REF. Validate output stability under cable loading and fault isolation by shorting each channel independently on a protected bench setup. Review [NCV8184 guidance](https://www.onsemi.com/download/data-sheet/pdf/ncv8184-d.pdf) against the measured ESR, effective capacitor values and mounted parts.

## Reproduction

From the motherboard directory, run `reports/layout/scripts/vcu.py` with KiCad 10 Python after the linked import. It reads the separate DDAQ file and writes the six local cells and two source maps. The integrator places them. After a full refill and save, use the same interpreter for `reports/layout/scripts/vcu_references.py Motherboard.kicad_pcb`. That reads the saved board and regenerates this report, the return-path CSVs and the retention ledger. Run `python3 reports/layout/scripts/vcu_impedance.py` with NumPy and SciPy for the impedance sensitivity CSV.
