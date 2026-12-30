# KiCad warning review

[All 203 individual dispositions](warnings.csv) include the KiCad descriptions, item UUIDs and positions. Grouped findings retain both items on one row. The [initial final-board DRC](drc.json) and [reopened DRC](reopened-drc.json) have identical warning lists. This review counts them once. No board or schematic items were excluded to clear warnings.

| Report section | Warnings | Disposition |
|---|---:|---|
| Board DRC | 40 | Missing courtyards. Check projected bounds below and obtain assembly clearance approval. |
| Board DRC | 3 | Retain J207, J302 and J304 with front silk trimmed at the laminate edge by [silk.py](scripts/silk.py). Verify ink after any library refresh. The pad audit against imported geometry passed. |
| Schematic parity | 29 | All are footprint name filter mismatches. Explicit schematic assignments and physical pad nets match [the verification record](verification.json). |
| ERC | 100 | Existing off-grid endpoints on the root sheet. Preserve schematic geometry. Recheck junctions after wire or grid edits. |
| ERC | 9 | Four embedded GND symbols and five AO3400A symbols differ from installed libraries. Preserve the embedded copies. The five transistor pad functions are 1 gate, 2 source and 3 drain. Compare any incoming library changes before updating. |
| ERC | 21 | K104–K107 use unspecified electrical pin types. Each warning pair shares the exported net listed in the CSV. Check relay variant, coil and contact numbering, loss of supply and shutdown behavior on hardware. |
| ERC | 1 | U202.2 SDX is bidirectional and tied to GND with power flag #FLG2. Confirm the strap for the purchased IC and ensure firmware leaves the auxiliary interface disabled. |

The board has **zero DRC errors and zero unconnected items**. The parity section still contains warnings. Its 29 filter checks cover H1–H4 grounded mounts, TP1–TP9 probe pads, J102 vertical 2×01 reset header, F201 0451003_MRL fuse and fourteen 1N4148WS diodes assigned SOD-323 with pin 1 cathode. The CSV documents each choice. Retain these explicit assignments through BOM and harness review. [Final ERC](erc.json) matches [baseline ERC](baseline/erc.json) by sheet path, severity, type, descriptions, item IDs, locations and multiplicity. All 131 findings predate placement.

## Closest pairs without full courtyard coverage

[Footprint envelopes](envelopes.csv) cover all 40 missing courtyards. These conservative axis-aligned bounds include library graphics and lands. For every pair with a box separation below 0.10 mm, the script also computes a nominal projected clearance using local VRML vertices at 2.54 mm per unit, in-plane footprint and model rotations, and the 2.00 × 1.25 mm F.Fab outline of a KiCad 0805 capacitor. Projected part bounds include modeled leads. Distances are in millimetres.

| Pair | Footprint boxes | Nominal part projections |
|---|---:|---:|
| D425 and C426 | −0.0174 | 0.5460 |
| D533 and U512 | 0.0780 | 0.9381 |
| U509 and C603 | 0.0926 | 0.6750 |
| U201 and C260 | 0.0950 | 0.8962 |

**D425 and C426** are the only overlapping footprint boxes. D425 silk extends to Y137.61239 while the C426 courtyard stroke begins at Y137.595. The [BAT54S_KL4 model](../../../../DDAQ/DDAQ/JLCImport.3dshapes/BAT54S_KL4.wrl) has a 1.40 × 1.45 half-span in board axes after its extra quarter turn. Its bounds end at X226.45 and Y137.45. C426 starts at X226.60 and Y137.975. The offsets of 0.150 in X and 0.525 in Y give a diagonal clearance of 0.5460. D533 and U512 are the closest positive footprint boxes. The script reports them for both references. The remaining footprint box gaps are at least 0.1624.

These measurements omit dimensional variation, placement accuracy, solder, nozzle and rework clearances. Obtain assembly review for the actual packages. See also the [plug, fuse and enclosure review](mechanical.md).

## Inherited check settings

The [original project](baseline/original.kicad_pro) ignored five board checks. All five now run at warning severity. Missing courtyards and footprint filters produced the findings above. Footprint component type, tracks off via centers and tuning-profile geometry produced none. Both final board reports show an empty ignored list. The original and final board and schematic exclusion arrays are empty.

The schematic retains its original four ignored ERC checks. A single global label and four-way junctions need schematic inspection during wiring edits. Simulation model checks need a separate simulation review. The PCB parity pass independently reports footprint filters. The saved ERC reports cover only enabled checks. No new schematic suppression was added.

Run `python3 reports/layout/scripts/warnings.py` from the project directory after regenerating the KiCad and verification reports. It compares the saved results and writes only [warnings.csv](warnings.csv).
