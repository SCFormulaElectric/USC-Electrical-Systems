# SCFE27 motherboard • four-layer layout review

**All 545 footprints are placed. All 426 nets pass connectivity. KiCad reports zero opens and zero DRC errors after refill and reopen.** This is an engineering sample layout. Hold fabrication, harness release and vehicle power until the electrical, mechanical and assembly checks below are closed.

[Interactive board and pin finder](review.html) · [Editable PCB](../../Motherboard.kicad_pcb) · [Matched KiCad project](../../../Motherboard_review/Motherboard.kicad_pro) · [Dimensioned drawing](mechanical.svg) · [Verification](verification.json) · [Reproduction](reproduce.md)

![Annotated component view](views/top-annotated.svg)

## What was delivered

The board measures **274 × 166 mm**. All components sit on F.Cu. The layout includes 5,383 tracks, 1,043 conventional through vias and 36 filled zones. It retains 205 placements derived from donor groups, 1,802.52 mm of unique donor track and 106 donor vias. See the [reconciliation by source and layer](reuse.md), [BSPD and relay maps](donor-checks/retention.md) and [controller review](VCU.md). Zone area and duplicate templates receive no donor length credit.

The [VCU integration](integration.md) adds the two removable BSPD monitors and J208. PE13 remains the buzzer output. Configure PE12 and PE14 as inputs with no internal pulls. The [retention audit](integration.json) confirms every prior placement, track and via survived.

Both projects use the upstream 0.60 mm minimum via diameter. Only the land of the USB supply via under U223 grew, with the 0.30 mm drill and position preserved. The routed PCB and [package rules](../../Motherboard.kicad_dru) sit beside the live schematic. The separate **Motherboard_review** project at the same directory depth has the same board and sources plus the complete checked settings. Use it to review the stricter findings and net classes. Keep future circuit edits in the main project. [Recovery and settings reconciliation](reproduce.md) explain both copies.

### KiCad 10.0.6 results

| Check | Observation |
|---|---|
| Empty baseline | [DRC](baseline/drc.json) showed zero opens despite an invalid outline and 199 reported missing footprints. The [ERC baseline](baseline/erc.json) predates the VCU update. [XML](baseline/base.xml) and [BOM](baseline/bom.csv) reflect the updated design. |
| Schematic | Eight active sheets including the root. The legacy Cooling_Control file remains disconnected. [Final XML](final.xml) matches the integrated component records and 1,615 distinct numbered pins. File hashes cover root, active and inactive sheets and both library tables. |
| Footprint and pad audit | [545 references](parts.csv), 1,782 [physical pads](pads.csv), 1,692 numbered lands, including duplicate terminals, unconnected pins and exposed-pad holes. All schematic paths and instance IDs retained from linked import. No duplicate UUID, missing land or unassigned routed net. R412 is the sole DNP. Keep the 22 BOM exclusions separate from board population. |
| Physical connectivity | [426 of 426 net groups](connectivity.csv) reach every expected physical terminal. No mixed-net terminal group, short or unconnected item. This includes singleton NC nets. No routing via drill intersects an exposed top pad. |
| Strict project | [Saved fill](drc.json) and [reopened board](reopened-drc.json) agree. Zero errors, zero opens, 43 board warnings and **29 footprint-filter parity warnings**. No ignored DRC checks or exclusions. Full parity output remains nonempty. No pad, net, value, footprint assignment or schematic identity discrepancy was found. |
| Original project | [Independent run](original-project-drc.json) with the main project settings and approved package rules found zero errors, zero opens, zero parity entries and three footprint graphics warnings. Five inherited ignored tests explain the difference. The strict report governs review. |
| ERC and guard | [Zero errors and 131 warnings](erc.json), unchanged item for item. [Reset simulation](reset_guard.txt) passed 2,220 fault sequences, held and repeated requests, nominal 79.299 ms window. This checks the model only. |
| Findings | [Warning register](warnings.csv) and [dispositions](warnings.md) cover all 203 warnings. Forty footprints lack courtyards. Only the board-local silk changed on J207, J302 and J304. Twenty-nine explicit source assignments fail symbol name filters. Those warnings require source review. |

## Placement and return paths

Board coordinates start at the upper-left of F.Cu. The harness edge lies at the bottom. The [mechanical report](mechanical.md) separates PCB drills from enclosure apertures, latch and tool envelopes. [J301 cavity table](../J301-DRC23-64PAA.tsv) matches all 64 pad positions and names.

| Option | Mechanical and electrical comparison |
|---|---|
| Compact study, 268 × 166 | Both main jacks face the common wall. At X261, Y159 the H3 envelope starts around X257.1 and interferes with the J303 envelope ending at X258.525. Moving H3 inward along the edge to Y141 disrupts the corner pattern. A far-right U509 location puts the V7 supply roughly a board width from U502 across relay and sensor corridors. A central indicator row competes with analog breakouts. The rigid relay, BSPD and controller groups fit, with less room to retain escapes. |
| Selected, 274 × 166 | An extra 996 mm² restores four symmetrical corner mounts. H1–H4 centers are (7,7), (267,7), (267,159), (7,159). J303 stays by the main protection and cooling switches. The preregulator is near (100.5,95.8), with U502 and U503 above the MCU. V7 serves multiple branches with 221.61 mm total copper. Indicators move to the upper right. The BSPD and relay cells retain their mapped local circuits. CAN sits beside J301. A dedicated corridor serves the lower fuse bank. |

J301 and J303 face down toward +Y with **9.00 and 10.40 mm independent setbacks**. J207 and J302 face left. J206 is vertical on that edge. J208 requires top access for measurement. J304 faces up the page and J102 plugs in from above. No connector edge was exchanged. The main headers need a provisional **6.86 mm step** behind one exterior wall. A flat common seat is unresolved. See [port holes](port-holes.csv) and [puller projections](service-gaps.csv).

F.Cu carries the components, high-current stages, oscillator, USB and local control loops. In1.Cu is the ground reference without routed traces. In2.Cu distributes LV_12V and 3.3 V with local GND under SWD and CAN, shutdown reinforcement and 49 routed segments totaling 223.21 mm. B.Cu carries secondary routes, parallel buses and GND fill. Two internal grounds would improve the reference for bottom signals but move both large rail networks into occupied outer channels around the fuse and MCU escapes. The selected split preserves the main current distribution on four layers. Antipads and bottom transitions still need EMC review.

- USB stays on F.Cu with 33.42 and 32.71 mm summed branch lengths. Its trunk, HSE, TIMER and I_SENSE have continuous In1 ground below sampled centerlines. The [field estimate](vcu-impedance.csv) gives 87.48 Ω USB and 115.86 Ω CAN for uniform coupled sections with 10 µm mask. Connector escapes and taps interrupt this ideal geometry.
- CAN1_L includes 29.09 mm on B.Cu with 5.62 mm lacking immediate plane fill. CAN1’s multiple harness taps, J302 entry, SWD crossings and the IMU’s partial 3.3 V reference need physical signal and susceptibility tests. See [return coverage](vcu-return-check.csv) and [individual gaps](vcu-return-gaps.csv).
- LEM_CH2 remains on F.Cu. LEM_CH1 has 9.71 mm on the back and REF_HALF has 20.78 mm there. BRAKE_RAW is a long shared input with 162.05 mm on the back across two power references and six transitions overall. These are noise risks. Inspect reference movement during PWM, load dump simulation and relay switching. Verify margins before freezing routing. Preserve separate CH1 hardware and CH2 ADC paths and the independent BSPD.
- See [cross-section and assembly limits](fabrication.md), [power review](power-review.md) and [DC result tables](power-results.md). [The VCU review](VCU.md) covers regulator loops, component values, ADC, MCU pin changes, ESD and termination. The [donor ledger](donor-checks/retention.md) identifies the individual coil, clamp and reset guard circuits.

## Operating assumptions and decisions

The supplied battery range is approximately **11–14.4 V**, pump running current **6–7 A**. The [older cooling BOM](https://docs.google.com/spreadsheets/d/1sfPTC2g5hBa6p0UfbMDH4TcR4YeKQGWYQTzou3W0-u4/edit) names a Pierburg CWA150, 7.09578.00.0. Its [datasheet](https://tecomotive.com/download/datasheets/CWA150_EN.pdf) supports a 15 A sensitivity case and flags reduced power below 12 V. The fan listing and linked product do not establish a reliable installed part. The [cooling notes](https://docs.google.com/document/d/14Y1PNu4MC4wJy1WB-prKor_RZ-DdkdGasuos_e0BNe8/edit) leave the current vehicle configuration unconfirmed. Verify labels, stall behavior, fuse and controller compatibility. Old PD12 and external ADC assumptions were excluded.

At 85 °C modeled copper, a 12 A main load including 8 A fan contributes 43.4 mV along the main and local fan loop. A separate 7 A pump contributes 2.0 mV through J303.5–6. Adding parallel copper to the three relay links reduced the modeled shutdown path from 262.5 to **223.5 mV at 2 A** from R401.2 through J301.53. Including the common 12 A positive path gives about 237.4 mV. A hypothetical 3.9 A, 75 ms pickup still costs 436 mV in the shutdown branch alone. The 250 mV copper budget and 65 °C air plus 20 °C rise are assumptions. Contacts, fuses, semiconductors and harness add losses. The thermal screen flags the shunt and fan switch necks and individual 0.30 mm via barrels. No load rating is implied.

### Release holds and bench checklist

Perform these checks with appropriate isolation, guarded current limits and the tractive system disconnected. No physical test, order or vehicle energization was performed.

- [ ] **Harness.** Resolve [CHK numbering](https://docs.google.com/spreadsheets/d/1uotDbN3Er6caeTzkFsDw1RrS0Ayrcd4nQHYzwXeCp2w/edit?gid=1116651033) against the [connector comparison](../schematic-audit-e3605d6/connector-comparison.tsv). All 35 positions 27–61 disagree by equal number. 62–64 lack a CHK entry. Prove the crosswalk using actual cavity marks, mating drawings and conductor continuity. J301.31 and .33 are NC, .32 is pump PWM. Verify roll hoop, inverter enable, shield bonds, both CAN buses and J304.
- [ ] **Fit.** Resolve TE’s 1.57 mm recommended maximum versus nominal 1.60 mm, the 0.2032 mm alignment post discrepancy, J303 finished holes and aperture hand, compressed seals and stepped panel. Check all plugs together, lid, strain relief, fuse puller, C428 vent and support, reset cable, SWD, JP501/502, test access and four possible chassis bonds. Prove fit on coupons and a mated sample.
- [ ] **Fabrication.** Confirm copper stack, via plating, all PTH tolerances, impedance coupon, 54 filled and capped eFuse EP holes, IMU stencil, solder wetting and component variants. Resolve courtyards and missing models. Verify C428 polarity, relay suffix, R412 DNP, all nine insert ratings and unpopulated links.
- [ ] **Protection.** Confirm actual simultaneous schedule, startup and fault pulses, battery fault current, harness and external pump fuse, thermal and drop budgets. Use instrumented loads across the supply range. Measure shunt Kelvin accuracy, leg currents, hot spots, fuse coordination, C428 inrush, source reversal protection, fan clamp energy, both return paths, eFuse faults and loss of control. Verify the off-board brush suppression and any ferrite. See [J303](../J303.md) and [GLV protection](../glv-protection.md).
- [ ] **BSPD monitors.** Verify thresholds, loading and interference with both links fitted and removed. Remove R282 and R285 after bring-up. See [test details](integration.md).
- [ ] **Safety.** Verify independent brake sensor calibration, R22 at 51.1 kΩ, TP8 worst-case rising trip ≤1.750 V, polarity and fault windows. Confirm current transducer type, saturation and independence. Exercise sensor supply and return faults, loss of either channel, reference drift, leakage, timing and reset with the controller held in reset. Test K106 → K105 → K104 → K107 individually for pickup, dropout on short faults, seal-in, loss of power, stuck or held reset and prevention of automatic restart. Resolve the [schematic audit](../schematic-audit-e3605d6/README.md) with the as-built vehicle team.
- [ ] **Controls.** Verify regulator startup, USB-only operation and power handover without backfeed. Check HSE, SWD, boot and RTC. Confirm IMU axis and SDX strap, ADC channels, pedal plausibility, CAN termination, stub lengths, transceiver protection, status lamps, roll hoop and firmware fault reactions. Measure transient immunity, noise, vibration and thermal cycling on a populated engineering sample.

## Visual evidence

[Annotated underside](views/bottom-annotated.svg) · [Harness elevation](views/front.png) · [Left elevation](views/left.png) · [Panel and wall drawings](mechanical.svg) · [Copper](views/copper.png) · [Mask, paste and silk](views/surfaces.png) · [Profile, assembly and drills](views/assembly.png) · [Native SVG layers](views/layers/) · [Drill report](views/drills/report.txt)

See the [J303 close-up](views/J303.png) and [drawing-based fit model limitations](J303-model.md). The native KiCad renders omit some package models. The component callouts use amber outlines for the main gaps. The drawing supplies provisional mating envelopes. The rear render is viewed from underneath with X reversed. Plot coordinates retain the component-side datum throughout.
