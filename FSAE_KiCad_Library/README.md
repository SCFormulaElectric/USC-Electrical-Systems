# KiCad library access for 2026–27

Open the board’s **.kicad_pro** from a full checkout in KiCad 10 with the standard symbol, footprint and 3D model libraries installed. Keep this folder next to `2026-27`. The project tables use [KiCad’s project directory variable](https://docs.kicad.org/10.0/en/kicad/kicad.html) `${KIPRJMOD}`. For 18 of the 19 current PCB projects, the assigned symbols and footprints resolve without custom global tables, EasyEDA or the JLCPCB plugin. **Motherboard_2027/RelayBoard** still needs external libraries.

A saved board contains its placed footprints and a schematic contains cached symbol drawings. They can look intact even when selecting, reusing or updating a library part fails. Models are separate files. **Review updates before accepting them**, especially for the original BSPD and Rollhoop Board.

## Access audit

KiCad 10.0.6 on macOS, 26 December 2026. The committed baseline is `a8ef58f`. The comparison covers the tracked projects in a separate checkout.

| Snapshot | Projects with PCBs | Unresolved footprint IDs | Unresolved symbol IDs | Missing 3D file links |
|---|---:|---:|---:|---:|
| Committed baseline | 19 | 98 / 419 | 180 / 603 | 258 / 809 |
| With shared libraries | 19 | 13 / 423 | 21 / 603 | 35 / 816 |

Each symbol or footprint ID counts once per project across its PCB and linked sheets. Each model link counts once per placement. Blank footprint assignments do not count as failed lookups. The model check looks for files on disk, including KiCad's installed models and same-name STEP counterparts of old WRL references. It does not validate model fit, orientation or fidelity. This was an isolated file and CLI test, without a Windows or Linux GUI test.

- 14 layouts contain 978 footprints. Five PCB files are empty. Of the 14 populated layouts, four have every assigned model file available. 162 placements have no model assigned, including holes, logos and test pads. Both Celltap boards lack models for 15 fuses each.
- KiCad read all 219 shared footprints and all 25 shared symbol libraries in temporary copies. The project lookup check also covered nonempty references in all 55 current schematic files, including detached sheets and wiring diagrams.
- Netlist exports before and after have identical groups of connected reference and pin numbers for all 19 root schematics. Only library identifiers and 3D links were edited in the designs. The seven added Positive Celltap connector links use the exact transforms in the matching shared footprints.
- KiCad can flag cached symbol and footprint differences even when a library resolves. Check the differences before updating placed parts.
- A separate pad comparison checked numbers, relative positions, dimensions, drill sizes, shapes and angles for nonsquare pads. Eleven original BSPD placements differ from the installed stock library (R1–R8, J1, D1 and C4). Precharge Molex1 has a 0.000001 mm drill rounding differences. No pads or routes were rewritten.

## Per-project results

The first two numeric columns give missing footprint and symbol IDs **before** the repairs. Both are zero after repair except for the unchanged RelayBoard. The model column gives found links out of assigned links after repair. A dash means an empty board. The last column counts placed footprints without any model link.

| PCB under 2026-27 | FP before | Symbols before | Placed | Models found | No model |
|---|---:|---:|---:|---:|---:|
| `Boards/BMS_Daughterboard_2027/BMS_Daughterboard_2027` | 17 | 25 | 113 | 99/101 | 12 |
| `Boards/BSPD/BSPD_6_2027` | 1 | 2 | 32 | 19/20 | 12 |
| `Boards/BSPD/BSPD_Test_PCB/BSPD_Test_PCB` | 7 | 18 | 0 | — | 0 |
| `Boards/Celltap_Boards/Negative_Celltap_2027/Negative_Celltap_2027` | 4 | 3 | 46 | 7/7 | 39 |
| `Boards/Celltap_Boards/Positive_Celltap_2027/Positive_Celltap_2027` | 3 | 3 | 46 | 7/7 | 39 |
| `Boards/DDAQ/DDAQ/DDAQ` | 1 | 16 | 235 | 226/226 | 9 |
| `Boards/Discharge_2027/Discharge_2027` | 1 | 0 | 22 | 14/14 | 8 |
| `Boards/Motherboard_2027/Motherboard/BSPD_2027/original/BSPD_5` | 1 | 3 | 24 | 19/24 | 0 |
| `Boards/Motherboard_2027/Motherboard/BSPD_2027/revised/BSPD_2027` | 0 | 0 | 86 | 71/73 | 13 |
| `Boards/Motherboard_2027/Motherboard/Motherboard` | 1 | 1 | 0 | — | 0 |
| `Boards/Motherboard_2027/RelayBoard/relayBoard` | 13 | 21 | 75 | 66/71 | 4 |
| `Boards/Motherboard_HVBP_2027/Motherboard_HVBP_2027/Motherboard_HVBP_2027` | 1 | 1 | 0 | — | 0 |
| `Boards/Precharge_2027/Precharge_2027` | 19 | 32 | 92 | 80/83 | 9 |
| `Boards/Rollhoop Board/Rollhoop Board` | 1 | 21 | 57 | 52/56 | 1 |
| `Boards/VCU/VCU/VCU` | 21 | 23 | 80 | 75/78 | 2 |
| `Boards/VIL_RML_2027/Production_COPY/integrated_vil_rml` | 1 | 0 | 39 | 25/30 | 9 |
| `Boards/VIL_RML_2027/Simulation_COPY/integrated_vil_rml` | 1 | 0 | 31 | 21/26 | 5 |
| `Schematics/BMS_Test_Wiring_Diagram/CellTap` | 5 | 5 | 0 | — | 0 |
| `Schematics/Chargecart/Charge Cart/chargecart` | 0 | 6 | 0 | — | 0 |

The original `Motherboard_2027/RelayBoard` retains 13 unresolved footprint IDs, 21 unresolved symbol IDs and five missing model links. Its files are unchanged.

## Missing 3D files

The BSPD trimmer and Precharge converter need the original CAD files in `FSAE.3dshapes`. The RelayBoard uses an external EasyEDA path. The remaining links reference stock models absent from the tested installation. A separate unused Celltap footprint, `FUSC10948X488N`, refers to the unavailable `FUSE-SMD_L10.9-W4.8.step`.

| Missing file | Affected placements |
|---|---|
| `ESP32-WROOM-32D.step` | VCU U3 |
| `Fuse_Littelfuse-NANO2-451_453.step` | BSPD_2027 F1 |
| `HTSOP-8-1EP_3.9x4.9mm_Pitch1.27mm.step` | VCU U28 |
| `Molex_Micro-Fit_3.0_43045-0212_2x01_P3.00mm_Vertical.step` | Rollhoop Board E-Stops1, Speaker1, Speaker2 · Production_COPY LED2, Molex1, Molex2 · Simulation_COPY LED2, Molex1, Molex2 |
| `Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical.step` | Production_COPY J1 · Simulation_COPY J1 |
| `Molex_Micro-Fit_3.0_43045-0612_2x03_P3.00mm_Vertical.step` | BSPD_6_2027 J1 · BSPD_2027 J1 · Rollhoop Board J4 |
| `Molex_Micro-Fit_3.0_43045-0612_2x03_P3.00mm_Vertical.wrl` | BSPD_5 J1 |
| `Molex_Micro-Fit_3.0_43045-0812_2x04_P3.00mm_Vertical.wrl` | Precharge_2027 J1 |
| `Molex_Micro-Fit_3.0_43045-1200_2x06_P3.00mm_Horizontal.step` | relayBoard J1 |
| `Molex_Micro-Fit_3.0_43650-0215_1x02_P3.00mm_Vertical.step` | BMS_Daughterboard_2027 CN1, CN2 |
| `RELAYS-TH_HF42F-XX-2HSX-XXX.wrl` | relayBoard K4, K5, K6, K7 |
| `T93YA103KT20.stp` | BSPD_5 R10, R11, R12, R9 |
| `TO-247-3_Horizontal_TabDown.step` | Production_COPY Q3 · Simulation_COPY Q3 |
| `USB_Micro-AB_Molex_47590-0001.step` | VCU J7 |
| `mps_dcdc_ncs3s_sc_a.step` | Precharge_2027 U6, U8 |

## Shared files and variants

- `FSAE.pretty` contains 193 footprints. Every distinct .kicad_mod filename from the current 2026–27 folders is represented. Working project libraries remain in place. Some legacy nicknames point to the shared folder so existing references still resolve.
- `Precharge.pretty` keeps six variants exported from the layout. For example, R31 and R20 use different pad dimensions despite sharing the old R0603 name. The Murata 1212 footprint is a copy of the six-pad land pattern already used for U6 and U8 with the 1212 value and a 1205 library identifier. Confirm it against the intended part before reuse.
- `PCM_JLCPCB.pretty` contains 20 parts and uses the matching STEP files in `FSAE.3dshapes`. Source files come from [CDFER’s archived JLCPCB library](https://github.com/CDFER/JLCPCB-Kicad-Library/tree/de4e6c46525568f1f4212707a12ff830eb1f63dc/Archived-Symbols-Footprints/JLCPCB-Kicad-Footprints). See [the MIT license](LICENSE-CDFER.txt). The JLCPCB symbol snapshots retain the designs’ stored definitions.
- `FSAE.kicad_sym` and `Symbols/` include symbols recovered from schematic caches. The two Charge Cart projects have different DC1/DC2 positions on the Elcon symbol. The ESD2CAN symbol has different pin names across DDAQ, Rollhoop and the HVBP diagram. Those definitions are separate. Review them before unifying or updating symbols.
- Other sources include the team's older VCU development files, the local EasyEDA library and EasyEDA imports for C5277086, C2929500, C285392, C435835, C720563, C638649, C19632640, C5355564, C385109, C30242, C1002, C505021 and C70055. Model links in shared footprint files are relative to the library folder. The updated boards use project-relative or KiCad paths for models.
- For new parts, prefer the FSAE nickname. Add any associated 3D files in the same change. Check the path again after placing the part on a board in a different project directory.

## Historical copies

The 15 committed PCB snapshots below were checked separately and left unchanged. This table counts unresolved references in the committed version. Local backups and .history folders are excluded.

| Archived PCB under 2026-27/Boards | Missing footprints | Missing symbols | Missing model links |
|---|---:|---:|---:|
| `Motherboard_2027/Motherboard/BSPD_2027/history/R1_onboard_latch_before_R2_2026-10-30/original/BSPD_5.kicad_pcb` | 1 | 3 | 5 |
| `Motherboard_2027/Motherboard/BSPD_2027/history/R1_onboard_latch_before_R2_2026-10-30/revised/BSPD_2027.kicad_pcb` | 0 | 0 | 2 |
| `Motherboard_2027/Motherboard/BSPD_2027/history/before_GND_symbol_conversion_2026-11-01/revised/BSPD_2027.kicad_pcb` | 0 | 1 | 2 |
| `Motherboard_2027/Motherboard/BSPD_2027/history/before_nonlatching_restore_2026-11-01_fc4046e2/original/BSPD_5.kicad_pcb` | 1 | 3 | 5 |
| `Motherboard_2027/Motherboard/BSPD_2027/history/before_nonlatching_restore_2026-11-01_fc4046e2/revised/BSPD_2027.kicad_pcb` | 0 | 1 | 2 |
| `Motherboard_2027/Motherboard/BSPD_2027/history/before_nonlatching_restore_2026-11-01_fc4046e2/revised/_restore_backup_2026-11-01T18-11-51-194/BSPD_2027.kicad_pcb` | 0 | 18 | 2 |
| `VIL_RML_2027/Earlier_Versions/Production_COPY_before_Aric_2026-11-11/integrated_vil_rml.kicad_pcb` | 1 | 0 | 5 |
| `VIL_RML_2027/Earlier_Versions/RML-VIL_2027/RML_2027/RML-26_V2.kicad_pcb` | 2 | 0 | 5 |
| `VIL_RML_2027/Earlier_Versions/RML-VIL_2027/VIL_RML/VIL_RML.kicad_pcb` | 0 | 0 | 0 |
| `VIL_RML_2027/Earlier_Versions/RML-VIL_2027/VIL_RML/VIL_RML_lowV_SIM/VIL_RML_lowV_SIM.kicad_pcb` | 0 | 0 | 0 |
| `VIL_RML_2027/Earlier_Versions/RML-VIL_2027/VIL_RML/vil_rml_fullSIM/vil_rml_fullSIM.kicad_pcb` | 0 | 0 | 0 |
| `VIL_RML_2027/Earlier_Versions/RML-VIL_2027/int2_RML_VIL/rml ett vil.kicad_pcb` | 1 | 0 | 0 |
| `VIL_RML_2027/Earlier_Versions/RML-VIL_2027/int_RML_VIL/int_RML_VIL.kicad_pcb` | 0 | 0 | 0 |
| `VIL_RML_2027/Earlier_Versions/RML_VIL_2027/RML_2027/RML-26_V2.kicad_pcb` | 2 | 0 | 5 |
| `VIL_RML_2027/Earlier_Versions/VIL_RML/VIL_RML_SIM/VIL_RML_SIM.kicad_pcb` | 0 | 0 | 0 |
