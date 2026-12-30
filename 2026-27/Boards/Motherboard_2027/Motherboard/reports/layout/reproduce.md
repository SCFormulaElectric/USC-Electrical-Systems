# Reproduce or restore this review

All commands below start from the same-depth copy of the motherboard in the repository. The complete evidence is in the main project's reports/layout. The sibling [Motherboard_review](../../../Motherboard_review/Motherboard.kicad_pro) holds the stricter, independently openable project with the integrated schematic and library tables. It uses the same relative paths back to the shared FSAE library and DDAQ model tree. Keep both dependencies available.

## VCU update

The integrated import, XML and BOM include the new monitor and socket. The original [hash list](baseline/hashes.txt), empty-board evidence and archived intermediate stages predate this update. The VCU sheet has a separate digest in verify.py. The latest merge raises the original minimum via diameter from 0.50 to 0.60 mm in both projects. The scripts apply this one change to the historical baseline before comparing constraints. Commit `07202b7` contains the previous routed board and its original evidence. From the main project in a Git checkout with both copies present, run `python3 reports/layout/scripts/integration.py` after verification to compare against that commit. For a scratch tree, pass the original repository root as the first argument.

## Recovery

- The original [empty board](baseline/empty.kicad_pcb), [project file](baseline/original.kicad_pro), [status](baseline/status.txt), [lock list](baseline/locks.txt) and [source hashes](baseline/hashes.txt) are retained. The local ignored backup is `Motherboard-backups/SCFE27-layout-original.tar.gz` in the main project. Its SHA-256 is `3705397b6b9ceb8b5090510f0967d290ef3cdb57ac5fc3323c0ba33edf2b8ab6`. It includes the working motherboard, untracked and ignored files, both local donors, DDAQ and the shared library. Extract only to a new empty directory. Lock files in the snapshot are historical records. Never copy those into an active session.
- [Linked import](checkpoints/import.kicad_pcb) anchors the identity comparison. [Intermediate checkpoints](checkpoints/stages.zip) include placement, reuse, reserved distribution, a partially routed board, and route3 before final reinforcement and legend. They are deliberately incomplete and use the main library tables when restored under the project name. Refill after any restore.
- No existing editor lock was removed. The active project file contained user changes. The initial layout replaced the empty board. The VCU integration and upstream merge then updated the active sheets, PCB and settings described above. The [verified project file](matched/Motherboard.kicad_pro) adds net class defaults, presets and enables five previously ignored DRC checks. To adopt it in the primary project after saving and closing KiCad, run `python3 reports/layout/scripts/adopt_settings.py` there. This optional helper refuses changed inputs. On drift, compare the original, current and matched project files and merge only the intended design settings and net settings. Never replace later schematic work with the review copy.

## Run it again

Use the validated KiCad 10.0.6 macOS application with its stock libraries and Python bundle. A complete disposable copy preserves the depths for model and table references. Run this block from the **repository root**. It leaves the original and review projects alone.

```sh
set -eu
M=2026-27/Boards/Motherboard_2027/Motherboard
T=$(mktemp -d)
mkdir -p "$T/2026-27/Boards/Motherboard_2027"
cp -R FSAE_KiCad_Library "$T/"
cp -R 2026-27/Boards/DDAQ "$T/2026-27/Boards/"
rsync -a --exclude='*-backups' --exclude='*.lck' --exclude='*.kicad_prl' "$M/" "$T/$M/"
cd "$T/$M"
touch .layout-scratch
L=reports/layout
S=$L/scripts
cp "$L/matched/Motherboard.kicad_pro" .
sh "$S/verify.sh"
sh "$S/replay.sh"
```

The first pass exports the live XML and ERC, saves the refill, checks again from disk, runs the reset guard and compares the terminals, identities, rules, geometry and warnings. An enabled KiCad CLI must be able to create its own runtime locks. A success exit code alone is insufficient. Inspect [verification.json](verification.json) and the two DRC reports. The strict project has 29 filter-only parity warnings. A changed warning set needs investigation.

The second pass reconstructs geometry. [layout.py](scripts/layout.py) starts from the import and transforms [relay and BSPD](relay_bspd.json), [VCU](vcu.json) and [power](power.json) modules. It builds the outline, stackup, distribution and zones. [replay.py](scripts/replay.py) replaces the temporary paths with the exact [copper ledger](copper.csv), adds the final SWD reference, back GND, shutdown reinforcements and six contact flares. [silk.py](scripts/silk.py) trims three overhanging silk outlines and adds 208 labels. [rules.py](scripts/rules.py) is run last because standalone pcbnew saves can create a default project file. The same full test suite then runs.

[Replay evidence](replay.json) compares independently regenerated files with the delivered board. The routed object UUIDs are fresh. The exact multiset comparison covers layer, net, endpoints, width, drill and length, ignoring only the copper UUID column. It also checks all parts and physical pads including their original identities, connectivity counts, missing courtyard bounds, label locations and the verification summary. To repeat the comparison, run `python3 reports/layout/scripts/compare.py /absolute/path/to/replay-copy` from a separate scratch copy containing the original reports. Human-written reviews, including the board hash in reuse.md, describe this saved revision.

## Design inputs and diagnostics

- KiCad Python is `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`. In another disposable copy, `import_board.py` reads the integrated [hierarchical XML](baseline/base.xml), loads each library land pattern and assigns instance paths, pad functions, attributes, DNP and nets. A new import creates new identities, so preserve the existing checkpoint when comparing. The source mapping scripts are `relay_bspd.py`, `vcu.py` and `power.py` (ordinary Python for power). Each module must be checked against a new export after a source edit. Frozen geometry is specific to this netlist.
- The routing work used hand-defined paths and via banks, physical connectivity groups from `io_route.py`, priority ordering and C++ grid searches with rerouting and local repairs. The source files `router.cpp` and `repair.cpp` are retained. Their standard input describes dimensions, occupied geometry, connected islands, priority and class. Compile with `c++ -O3 -std=c++20` in scratch space. The programs write routed.dat in their working directory. [Search history](checkpoints/routing.zip) preserves selected inputs, outputs and intermediate reports. The final ledger includes pruning, centering and manual adjustments that a fresh search would not reproduce.
- For graphics, run `sh reports/layout/scripts/views.sh`, `python3 reports/layout/scripts/gallery.py` and `python3 reports/layout/scripts/review.py` from the full scratch project. The drawing script reads the existing `reports/J301-DRC23-64PAA.tsv`. The interactive viewer needs its adjacent views directory. Component highlights on renders are projected approximations. Use the board or dimensioned SVG for measurements.
- Power calculations use `sh reports/layout/scripts/power_review.sh`. The optional POWER_PY environment variable selects Python with NumPy, SciPy and Pillow. The 2D electrostatic screen runs via `python3 reports/layout/scripts/vcu_impedance.py`. The gallery and DC mesh require rsvg-convert. The saved voltages apply to the final copper. After silkscreen changes all four copper SVGs, mask, paste, assembly and edge plots were identical apart from timestamps.
