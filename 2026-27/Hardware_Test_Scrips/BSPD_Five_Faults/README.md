# BSPD five-fault bench

Double-click **Run BSPD Five Faults.command** on macOS, or run
`python3 bspd_gui.py --five-faults`. Use **Simulate** to try it without hardware.
The quick test uses the PSU and scope VISA addresses. Disconnect the waveform
generator from the board. Connect EDU36311A CH1+ to J1-4 (brake), CH3+ to
J1-3 (current), and their returns to J1-5. Disable CH2/CH3 tracking.
Connect PSU CH2+ to J1-6 VIN and its return to J1-5. Start with all PSU outputs off.
Run enables VIN first (default 12 V, 50 mA limit) and verifies its PSU readback
within 0.3 V before applying sensor voltages. The default VIN current abort is
40 mA. Each sensor channel has a 10 mA current limit. Completion or Stop turns
off CH1 and CH3 before removing VIN. Scope CH2 measures J1-2 (BSPD_FAULT), referenced to J1-5 or TP9, with the
10 kΩ load from J1-2 to ground. The four-channel scope map in the profile
applies to the full bench.

**Run five faults** drives current low/high (0 and 5.00 V), brake low/high
(0 and 5.55 V), and hard braking with high current. CH2 must read HIGH before
each fault, LOW while applied, and HIGH after clearing it. For the combined
fault, each input alone must stay healthy at the sampling point, and the output
must be LOW when sampled after one second of overlap. This is a functional
check. Use the full timer suite for an input-to-output latency measurement.
The four window faults hold for 0.30 s each, recovery holds for 0.40 s,
and the combined fault holds for 2.0 s. CH2 is sampled halfway through
each hold. Measured CH2 voltages and verdicts are saved in the usual CSV and report.

CLI: `python3 bspd_bench.py --run bspd_bench.toml --five-faults`. Add
`--simulate` for a simulated run.

## Hardware setup

Use Python 3.11 or newer with Tk. From this folder, install the USB instrument drivers and list the connected instruments.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install pyvisa pyvisa-py pyusb libusb-package
.venv/bin/python bspd_bench.py --list
```

Set the PSU and scope VISA addresses in `bspd_bench.toml`. The supplied profile uses the existing bench's stimulus levels. The GUI displays commanded sensor voltages and reads permit on scope CH2.
