# BSPD bench test · Formula SAE 2027

Automated bring-up and verification of the BSPD 2027 R2 board (`Boards/Motherboard_2027/Motherboard/BSPD_2027/revised/`). It runs the test plan in `../RML_Bench/BSPD_2027_test_plan.md` and checks the board against FSAE 2027 EV.8.7:

- **EV.8.7.2:** hard braking together with 5 kW of current for more than 0.5 s must open the shutdown circuit.
- **EV.8.7.3:** an open or short in any sensor input must open it.

The same engine runs from a GUI on **macOS and Linux** or from the command line.

## Setup

Use Python 3.11+.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install pyvisa pyvisa-py pyusb libusb-package
.venv/bin/python bspd_bench.py --list          # find the four VISA addresses
```

Edit `bspd_bench.toml` (run `--init` to recreate it). Enter the PSU, generator and DMM addresses. The DSOX1204G address is prefilled for the same unit the RML bench uses.

The GUI needs Tk:
- **Linux (Arch):** `pacman -S tk`
- **macOS:** the python.org installer includes it; Homebrew needs `brew install python-tk`

**USB permissions on Linux:** pyvisa-py can only open the Keysight USB instruments if a udev rule allows it. Create `/etc/udev/rules.d/99-keysight.rules` containing `SUBSYSTEM=="usb", ATTR{idVendor}=="2a8d", MODE="0666"`, then replug the instruments.

## Wiring

| Instrument | Connection |
|---|---|
| EDU36311A **CH2** (30 V / 1 A) | J1-6 VIN, J1-5 GND. Never use CH1: it only goes to 6 V. |
| EDU33212A CH1 | J1-3 CURRENT_RAW |
| EDU33212A CH2 | J1-4 BRAKE_RAW |
| EDU34450A | Moved by the operator when the run prompts for it (test points, rails, resistance) |
| DSOX1204G CH1 | J1-2 BSPD_FAULT, with a 10 kΩ load to GND |
| DSOX1204G CH2 | J1-6 VIN. The run asks you to move it to C12 (TIMER) or U3-2 (POR_N) when needed. |
| DSOX1204G CH3 / CH4 | TP8 BRAKE_RAW / TP4 CURRENT_RAW |

Ground every instrument at J1-5 or TP9. Set probe attenuation on the scope itself. The generator output load is set to high-Z, so the programmed voltage is the open-circuit voltage. The board's ~20 kΩ input loads it by about 0.25 %, which is why trip points are read with the DMM at TP4/TP8.

## Running

**GUI:**
- Linux: run `./run_bspd_test.sh`, or install `bspd-bench.desktop`.
- macOS: double-click **Run BSPD Test.command**.

Tick the suites you want, then:
- **Check bench** runs the preflight with every output off.
- **Run** energises the bench.
- **Stop** shuts everything down safely.

Operator steps (move a probe, inspect the LEDs) appear as dialogs with Continue / Skip / Abort, or Pass / Fail for inspections. The **Simulate** box runs the whole flow against a model of the board, with no hardware connected.

**Command line:**

```sh
.venv/bin/python bspd_bench.py --check-bench bspd_bench.toml
.venv/bin/python bspd_bench.py --run bspd_bench.toml --suite power_up
.venv/bin/python bspd_bench.py --run bspd_bench.toml                      # all suites except soak
.venv/bin/python bspd_bench.py --run bspd_bench.toml --suite soak --soak 120
.venv/bin/python bspd_bench.py --run bspd_bench.toml --simulate --yes     # no hardware
```

**First time on real hardware:**
1. `--identify`, then `--check-bench`.
2. Run `power_up` on its own (50 mA limit).
3. Run the remaining suites one at a time before you run them all together.

**Results:** each run writes `runs/<UTC stamp>/` containing:
- `results.csv`, one row per check
- `report.md`
- `scope_*.csv` waveforms for the timer, scenarios, power-up and fail-safe captures

**Exit codes:**
- **0:** every check passed.
- **2:** something needs engineering review, or a step was skipped.
- **1:** a check failed or the run was aborted.

If the last row says `SHUTDOWN ERROR`, isolate the bench by hand.

## Suites

| Suite | What it checks |
|---|---|
| preflight | Instrument IDs, generator voltage limit enabled, PSU OVP and current limit read back, output LOW with VIN off. Always runs first. |
| unpowered | Visual pass/fail, then DMM resistance checks on J1 nets with the harness unplugged |
| power_up | VIN 3/6/9/12 V at 50 mA; fault with inputs open, healthy at 1.0 V/1.0 V; idle current; output held LOW until POR releases |
| rails_thresholds | 5V_REF, 5V and line regulation over VIN 11–16 V; REF_HALF and TP1–3/TP5–7, with limits scaled by the measured 5V_REF |
| supply_failsafe | UV trip/release and chatter; fail-safe VIN ramp captured with peak detect (no HIGH below UV); 10.5 V → LOW; VIN off → LOW; supervisor trip voltage |
| channel_thresholds | Each comparator's trip and release point (coarse then 2 mV fine steps, read at TP4/TP8) and its hysteresis |
| single_threshold_hold | Either threshold alone for 10 s, watched by a scope trigger, must never fault |
| wiring_faults | Open, short to GND and over-range on each input, plus both inputs open. Each must fault and recover without a power cycle. Optional manual 12 V tie and output-short steps. |
| timer | Trip latency both ways round; recovery; 150 ms no-trip; trip edge found by bisection to 1 ms; 200 on / 50 off ×10; repeatability ×10; optional TIMER RC check |
| noise_robustness | See below |
| output_stage | HIGH/LOW levels, 10–90 % edge times, LED checks, and re-trip after a power cycle with both inputs asserted |
| scenarios | S1–S8 from the test plan. The generator times the sensor steps; the scope measures the actual timing. |
| current_draw | Supply current healthy, in fault and tripped, at VIN 11/12/16 V |
| post_checks | Pass/fail record of the thermal soak and relay-board checks |
| soak | Repeated S1 laps and S3 trips for `--soak` minutes. The trip count must equal the S3 count, with zero spurious trips. |

### Tests added beyond the plan
The `noise_robustness` suite covers ground the test plan didn't:
- 1 ms current dips every 100 ms while both inputs are asserted. These reset C12, so the board never trips. That is compliant, since EV.8.7.2 requires more than 0.5 s continuous, so it is reported as INFO.
- Ripple on an asserted input: the board must still trip on time.
- Ripple on healthy inputs: no fault.
- The shortest release gap that fully resets the timer.

Other new checks elsewhere:
- `output_stage` reports how long the output is HIGH between POR release and the timer re-expiring after a power cycle with both inputs asserted. The relay board must not treat that window as healthy.

## Safety built into the engine

- **Back-feed rule:** sensor inputs are only driven while VIN is on and at least `min_vin_for_inputs`. They are switched off before VIN.
- **VIN limits:** the run refuses any VIN above 16 V. OVP and the current limit are set before the output is enabled.
- **Overcurrent abort:** VIN current is polled during every wait, and the run aborts above `abort_ma`.
- **Guaranteed shutdown:** any error, Stop or Ctrl-C switches the generator off first, then all PSU outputs, then reads the state back. The result is logged.
- **Single run:** a lock file in the temp folder stops two runs from driving the bench at once.
- **No unattended hardware runs:** `--yes` (auto-answer prompts) is refused without `--simulate`.

## Before the first real run

The SCPI commands in `bspd_instruments.py` follow the Keysight programming guides but have not been run against these instruments yet. On first use, confirm:
- **Generator burst idle level:** the `timer` suite checks that it idles at the healthy level before using bursts.
- **`SOUR:VOLT:LIM` support** on the EDU33212A. The preflight reads it back.
- **PSU channel list syntax** on the EDU36311A.
- **The MCP809 variant fitted.** The `supervisor_5v` limits assume 4.50 V.

The simulator (`bspd_sim.py`) is a behavioural model for testing the software. It is not evidence about the board.

## Developer tests

```sh
python3 -m unittest discover -s tests
```

These cover the analysis functions, a full simulated run that must pass, and three injected defects that must each fail: a slow timer, a missing UV comparator and a stuck brake comparator.
