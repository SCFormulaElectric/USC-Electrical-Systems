#!/usr/bin/env python3
"""BSPD 2027 R2 automated bench test.

Drives a Keysight EDU36311A (VIN), EDU33212A (CURRENT_RAW / BRAKE_RAW),
EDU34450A (precision reads) and DSOX1204G (BSPD_FAULT timing) through the
test plan in BSPD_2027_test_plan.md, and checks the board against FSAE 2027
EV.8.7 (BSPD) requirements.

  python bspd_bench.py --list                         instrument addresses
  python bspd_bench.py --init                         write bspd_bench.toml
  python bspd_bench.py --check-bench bspd_bench.toml  outputs-off preflight
  python bspd_bench.py --run bspd_bench.toml [--suite timer,scenarios] [--soak 120]
  python bspd_bench.py --run bspd_bench.toml --simulate --yes   no hardware

Exit codes: 0 pass, 1 fail or abort, 2 needs engineering review.
"""

import argparse
import csv
import json
import math
import signal
import sys
import tempfile
import time
import tomllib
import traceback
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

import bspd_analysis as an
from bspd_analysis import FAIL, INFO, PASS, REVIEW, SKIP

HERE = Path(__file__).resolve().parent
LOAD_FACTOR = 20000 / 20050  # generator 50 Ohm into the ~20 kOhm input divider

DEFAULT_PROFILE = """\
# BSPD 2027 R2 bench profile. Run `python bspd_bench.py --list` for addresses and
# `--check-bench bspd_bench.toml` before any powered suite.

[instruments]
psu = ""              # Keysight EDU36311A VISA address
gen = ""              # Keysight EDU33212A
dmm = ""              # Keysight EDU34450A
scope = "USB0::0x2A8D::0x0396::CN61307121::0::INSTR"  # DSOX1204G (same unit as the RML bench)
visa_backend = "@py"  # "@ivi" to use an installed Keysight IO Libraries backend
vin_channel = 2       # PSU output wired to J1-6 VIN. Must be a 30 V output (2 or 3), never CH1 (6 V)
current_channel = 1   # generator output wired to J1-3 CURRENT_RAW
brake_channel = 2     # generator output wired to J1-4 BRAKE_RAW

[scope]               # channel numbers; set probe attenuation on the scope itself
output = 1            # J1-2 BSPD_FAULT, with the 10 kOhm stand-in load to GND
vin = 2               # J1-6 VIN (moved to C12 / U3-2 only when the run prompts for it)
brake = 3             # TP8 BRAKE_RAW
current = 4           # TP4 CURRENT_RAW
range_output = [16.0, 6.0]   # [full-scale volts, offset volts]
range_vin = [20.0, 8.0]
range_input = [8.0, 3.0]
range_timer = [4.0, 2.0]
range_por = [8.0, 3.0]

[safety]
vin_nominal = 12.0
vin_max = 16.0        # never above 16 V (test plan)
ovp = 16.5
ilim_first_a = 0.050  # first power-up current limit
ilim_a = 0.100
abort_ma = 40.0       # abort the run if VIN current exceeds this
min_vin_for_inputs = 6.0  # sensor inputs are only driven above this VIN (back-feed rule)
gen_max_v = 8.0       # generator voltage limit; over-range tests use this level (> 5.36 V needed)

[levels]
out_state_v = 4.0     # HIGH/LOW decision level on BSPD_FAULT
out_low_max_v = 0.1
out_high = [9.0, 8.0, 10.5]   # [expected, lo, hi] into 10 kOhm
healthy_current = 1.0
healthy_brake = 1.0
asserted_current = 3.0
asserted_brake = 2.5
idle_ma = [15.0, 10.0, 20.0]

[nodes]               # [nominal, lo, hi] at 5V_REF = 5.000 V, scaled by the measured 5V_REF
I_LOW = [0.0495, 0.0488, 0.0502]
I_THRESH = [1.316, 1.312, 1.320]
I_HIGH = [2.440, 2.433, 2.447]
B_LOW = [0.400, 0.391, 0.409]
B_THRESH = [0.996, 0.993, 0.999]
B_HIGH = [2.680, 2.62, 2.74]
REF_HALF = [2.500, 2.492, 2.508]

[rails]
v5 = [5.0, 4.80, 5.20]
v5_ref = [5.0, 4.995, 5.005]
ref_line_mv = 2.0     # 5V_REF change over VIN 11-16 V
v5_line_v = 0.1

[trips]               # raw J1 volts [nominal, +/- tolerance]; tolerance includes LM2901 offset
current_low_fault = [0.099, 0.016]
current_on = [2.635, 0.020]
current_off = [2.622, 0.020]
current_high_fault = [4.880, 0.030]
brake_low_fault = [0.800, 0.020]
brake_on = [2.006, 0.020]
brake_off = [1.938, 0.020]
brake_high_fault = [5.359, 0.130]
coarse_step_v = 0.02
fine_step_v = 0.002

[timing]
timer_ms = [270, 220, 300]    # [expected, lo, hi]
rule_limit_ms = 500           # EV.8.7.2
fault_latency_ms = 5.0
recovery_ms = 5.0
edge_ms = 1.0                 # output 10-90 % rise/fall
por_min_ms = 100.0
uv_vin = [11.1, 10.9, 11.3]
supervisor_5v = [4.50, 4.35, 4.65]   # confirm against the fitted MCP809 variant
repeats = 10

[noise]
ripple_vpp = 0.2
healthy_ripple_vpp = 0.2
ripple_hz = 1000.0

[scenarios]
laps = 5

[resistance]          # ohms [lo, hi], harness unplugged; out-of-range readings are REVIEW
VIN = [100000.0, inf]
5V = [700.0, 1300.0]
CURRENT_RAW = [18000.0, 22000.0]
BRAKE_RAW = [18000.0, 22000.0]
BSPD_FAULT = [40000.0, 55000.0]
VP-5V_REF = [1000.0, inf]
"""


class SafetyError(RuntimeError):
    pass


class AbortRun(RuntimeError):
    pass


class TestError(RuntimeError):
    pass


def fmt(x):
    if x is None:
        return ""
    if isinstance(x, float):
        return "inf" if math.isinf(x) else f"{x:.6g}"
    return str(x)


# ---------------------------------------------------------------- output / UI
class UI:
    def __init__(self, events=False, yes=False):
        self.events, self.yes = events, yes

    def emit(self, event, **kw):
        if self.events:
            print(json.dumps({"event": event, **kw}), flush=True)

    def log(self, text):
        if self.events:
            self.emit("log", text=text)
        else:
            print(text, flush=True)

    def suite(self, name, title):
        if self.events:
            self.emit("suite", name=name, title=title)
        else:
            print(f"\n=== {title} ===", flush=True)

    def result(self, row):
        if self.events:
            self.emit("row", **row)
            return
        lim = ""
        if row["lo"] or row["hi"]:
            lim = f"  [{row['lo'] or '-inf'} .. {row['hi'] or 'inf'}]"
        note = f"  ({row['note']})" if row["note"] else ""
        print(f"  {row['verdict']:6} {row['test']}: {row['measured']} {row['unit']}{lim}{note}", flush=True)

    def ask(self, text, kind="continue"):
        if self.yes:
            answer = "pass" if kind == "passfail" else "continue"
            self.log(f"  [auto] {text} -> {answer}")
            return answer
        if self.events:
            self.emit("prompt", text=text, kind=kind)
            line = sys.stdin.readline()
            return line.strip().lower() if line else "abort"
        options = "[p]ass / [f]ail / [s]kip / [a]bort" if kind == "passfail" else "[Enter] continue / [s]kip / [a]bort"
        mapping = {"p": "pass", "f": "fail", "s": "skip", "a": "abort", "": "continue"}
        while True:
            try:
                reply = input(f"\n>>> {text}\n    {options}: ").strip().lower()
            except EOFError:
                return "abort"
            answer = mapping.get(reply[:1] if reply else "")
            if answer and (kind == "passfail") == (answer in ("pass", "fail")) or answer in ("skip", "abort"):
                return answer

    def done(self, code, verdict, outdir):
        if self.events:
            self.emit("done", code=code, verdict=verdict, outdir=str(outdir))
        else:
            print(f"\nResult: {verdict} (exit {code}). Results in {outdir}", flush=True)


class Recorder:
    FIELDS = ["utc", "suite", "test", "measured", "unit", "expected", "lo", "hi", "verdict", "note"]

    def __init__(self, outdir, ui):
        self.outdir, self.ui = outdir, ui
        self.rows = []
        self.stream = (outdir / "results.csv").open("x", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.stream, fieldnames=self.FIELDS)
        self.writer.writeheader()
        self.stream.flush()

    def add(self, suite, test, measured="", unit="", expected=None, lo=None, hi=None, verdict=INFO, note=""):
        row = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "suite": suite,
               "test": test, "measured": fmt(measured), "unit": unit, "expected": fmt(expected),
               "lo": fmt(lo), "hi": fmt(hi), "verdict": verdict, "note": note}
        self.rows.append(row)
        self.writer.writerow(row)
        self.stream.flush()
        self.ui.result(row)

    def verdicts(self):
        return [r["verdict"] for r in self.rows]

    def close(self):
        self.stream.close()

    def report(self, meta, code):
        verdict = {0: "PASS", 1: "FAIL", 2: "REVIEW"}[code]
        lines = [f"# BSPD 2027 bench report: {verdict}", ""]
        lines += [f"- {k}: {v}" for k, v in meta.items()]
        lines += ["", "| Suite | PASS | FAIL | REVIEW | SKIP | INFO |", "|---|---:|---:|---:|---:|---:|"]
        suites = list(dict.fromkeys(r["suite"] for r in self.rows))
        for s in suites:
            vs = [r["verdict"] for r in self.rows if r["suite"] == s]
            lines.append(f"| {s} | " + " | ".join(str(vs.count(v)) for v in (PASS, FAIL, REVIEW, SKIP, INFO)) + " |")
        for s in suites:
            lines += ["", f"## {s}", "", "| Test | Measured | Limits | Verdict | Note |", "|---|---|---|---|---|"]
            for r in (r for r in self.rows if r["suite"] == s):
                lim = f"{r['lo'] or '−∞'} … {r['hi'] or '∞'} {r['unit']}" if (r["lo"] or r["hi"]) else ""
                lines.append(f"| {r['test']} | {r['measured']} {r['unit']} | {lim} | {r['verdict']} | {r['note']} |")
        lines += ["", "Rule references: FSAE 2027 EV.8.7.2 (hard braking + 5 kW for > 0.5 s opens the shutdown "
                  "circuit), EV.8.7.3 (open or short in any sensor input), EV.8.7.1 (non-programmable). "
                  "Bench criteria come from BSPD_2027_test_plan.md. The relay board, harness and in-vehicle "
                  "EV.8.7.4 test are verified separately."]
        (self.outdir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


class RealClock:
    @staticmethod
    def now():
        return time.monotonic()

    @staticmethod
    def sleep(seconds):
        if seconds > 0:
            time.sleep(seconds)


# ---------------------------------------------------------------- bench
class Bench:
    """Instrument access with the safety rules enforced in code."""

    def __init__(self, cfg, ui, rec, psu, gen, dmm, scope, clock, outdir, board=None, five_faults=False):
        self.c, self.ui, self.rec = cfg, ui, rec
        self.psu, self.gen, self.dmm, self.scope, self.clock = psu, gen, dmm, scope, clock
        self.outdir, self.board = outdir, board
        self.s = cfg["safety"]
        lv = cfg["levels"]
        self.out_state = lv["out_state_v"]
        self.H = {"current": lv["healthy_current"], "brake": lv["healthy_brake"]}
        self.A = {"current": lv["asserted_current"], "brake": lv["asserted_brake"]}
        ins, sc = cfg["instruments"], cfg["scope"]
        self.gch = ({"brake": 1, "current": 3} if five_faults else
                    {"current": ins["current_channel"], "brake": ins["brake_channel"]})
        self.source = gen  # SensorSupply in the quick test, waveform generator in the full bench.
        self.sensor_max_v = 5.55 if five_faults else self.s["gen_max_v"]
        self.five_faults = five_faults
        self.s_out = 2 if five_faults else sc["output"]
        if not five_faults:
            self.s_vin = sc["vin"]
            self.sch = {"current": sc["current"], "brake": sc["brake"]}
        self.driven, self.cmd = set(), {}
        self.psu_on, self.vin = False, 0.0
        self.ref = None
        self.timer_edge = None
        self.suite = ""
        self._last_guard = -1e9

    # time and safety ---------------------------------------------------
    def now(self):
        return self.clock.now()

    def sleep(self, seconds):
        end = self.now() + seconds
        while True:
            remaining = end - self.now()
            if remaining <= 1e-9:
                break
            self.clock.sleep(min(remaining, 0.2))
            if self.now() - self._last_guard >= 0.2:
                self.guard()

    def guard(self):
        self._last_guard = self.now()
        if self.psu_on:
            ma = self.psu.read_current() * 1000
            if ma > self.s["abort_ma"]:
                raise SafetyError(f"VIN current {ma:.1f} mA exceeds the {self.s['abort_ma']:g} mA abort limit")

    def ask(self, text, kind="continue", probe=None):
        answer = self.ui.ask(text, kind)
        if answer == "abort":
            raise AbortRun(f"Operator aborted at: {text}")
        if self.board is not None and answer != "skip":
            self.board.apply_probe(probe)
        return answer

    def record(self, test, measured="", lo=None, hi=None, unit="", expected=None, note="", verdict=None, soft=False):
        v = verdict or an.verdict(measured if measured != "" else None, lo, hi, soft)
        self.rec.add(self.suite, test, measured, unit, expected, lo, hi, v, note)
        return v

    def record_manual(self, test, answer, note=""):
        v = {"pass": PASS, "fail": FAIL}.get(answer, SKIP)
        return self.record(test, answer, verdict=v, note=note)

    # power and inputs --------------------------------------------------
    def power_on(self, vin=None, ilim=None, settle=0.3):
        vin = self.s["vin_nominal"] if vin is None else vin
        ilim = self.s["ilim_a"] if ilim is None else ilim
        if vin > self.s["vin_max"]:
            raise SafetyError(f"VIN {vin} V exceeds vin_max")
        self.inputs_off()
        self.psu.set_current_limit(ilim)
        self.psu.set_ovp(self.s["ovp"])
        self.psu.set_voltage(vin)
        self.psu.output(True)
        self.psu_on, self.vin = True, vin
        if settle >= 0.1:
            self.sleep(settle)
            measured = self.psu.read_voltage()
            if abs(measured - vin) > 0.3:
                raise SafetyError(f"VIN reads {measured:.2f} V instead of {vin:g} V: check wiring and current limit")
        else:
            self.clock.sleep(settle)

    def wait_vin_ok(self, timeout=1.0):
        end = self.now() + timeout
        while self.psu.read_voltage() < self.s["min_vin_for_inputs"]:
            if self.now() > end:
                raise SafetyError("VIN did not rise above min_vin_for_inputs")
            self.clock.sleep(0.005)

    def set_vin(self, volts):
        if volts > self.s["vin_max"] + 1e-9:
            raise SafetyError(f"VIN {volts} V exceeds vin_max")
        if self.driven and volts < self.s["min_vin_for_inputs"] - 1e-9:
            raise SafetyError(f"VIN {volts} V would be below min_vin_for_inputs while inputs are driven")
        self.psu.set_voltage(volts)
        self.vin = volts

    def drive(self, current=None, brake=None):
        for name, volts in (("current", current), ("brake", brake)):
            if volts is None:
                continue
            if not self.psu_on or self.vin < self.s["min_vin_for_inputs"]:
                raise SafetyError("Sensor inputs may only be driven while VIN is on (back-feed rule)")
            if not 0 <= volts <= self.sensor_max_v + 1e-9:
                raise SafetyError(f"{name} {volts} V exceeds sensor voltage bounds")
            self.source.dc(self.gch[name], volts)
            if name not in self.driven:
                self.source.output(self.gch[name], True)
                self.driven.add(name)
            self.cmd[name] = volts
            if self.five_faults:
                self.ui.emit("sensor_setting", sensor=name, volts=volts)

    def open_input(self, name):
        self.source.output(self.gch[name], False)
        self.driven.discard(name)
        self.cmd[name] = 0.0

    def inputs_off(self):
        for name in ("current", "brake"):
            self.source.output(self.gch[name], False)
            if self.five_faults:
                self.ui.emit("sensor_setting", sensor=name, volts=None)
        self.driven.clear()
        self.cmd.clear()

    def healthy(self):
        self.drive(current=self.H["current"], brake=self.H["brake"])

    def power_off(self):
        self.inputs_off()
        if self.psu is None:
            return
        self.psu.output(False)
        self.psu.set_voltage(0.0)
        self.psu_on, self.vin = False, 0.0
        self.clock.sleep(0.3)

    def safe_shutdown(self):
        errors = []
        for name in ("current", "brake"):
            try:
                self.source.output(self.gch[name], False)
                if self.five_faults and self.source.is_on(self.gch[name]):
                    errors.append(f"sensor source {name} still reads ON")
            except Exception as exc:
                errors.append(f"sensor source {name}: {exc}")
        if self.psu is not None:
            try:
                self.psu.all_off()
                if self.psu.any_on():
                    errors.append("PSU output still reads ON")
            except Exception as exc:
                errors.append(f"PSU: {exc}")
        if self.five_faults:
            self.ui.emit("shutdown_state", confirmed=not errors)
        self.driven.clear()
        self.psu_on = False
        return errors

    # measurement helpers -------------------------------------------------
    def out(self):
        return self.scope.level(self.s_out)

    def is_high(self):
        return self.out() > self.out_state

    def capture(self, trig_ch, level, slope, full_range, pre, action, channels, peak=False, timeout=None):
        self.scope.arm(trig_ch, level, slope, full_range, pre, peak)
        action()
        if not self.scope.wait(timeout or full_range + 3.0, self.clock):
            return None
        return self.scope.fetch(channels)

    def watch(self, seconds, action=None):
        """True if BSPD_FAULT fell below out_state at any time during action + seconds."""
        self.scope.arm(self.s_out, self.out_state, "fall", 0.01, 0.005)
        if action:
            action()
        self.sleep(seconds)
        fired = self.scope.triggered()
        self.scope.stop()
        return fired

    def probe_dmm(self, net, where, record_skip=True):
        answer = self.ask(f"Move the DMM + lead to {where}, - lead to TP9 (GND). Continue when in place.",
                          probe={"dmm": net})
        if answer == "skip":
            if record_skip:
                self.record(f"{net}", verdict=SKIP, note="probe step skipped")
            return False
        return True

    def set_scope2(self, net, where):
        rng = {"vin": "range_vin", "timer": "range_timer", "por": "range_por"}[net]
        answer = self.ask(f"Move scope CH{self.s_vin} probe to {where}. Continue when in place.", probe={"scope2": net})
        if answer == "skip":
            return False
        self.scope.setup_channel(self.s_vin, *self.c["scope"][rng])
        return True

    def ref_scale(self):
        return (self.ref / 5.0) if self.ref else 1.0

    def save_trace(self, name, data, dt, t0):
        path = self.outdir / f"scope_{self.suite}_{name}.csv"
        chans = sorted(data)
        with path.open("w", newline="") as stream:
            w = csv.writer(stream)
            w.writerow(["t_s"] + [f"CH{c}_V" for c in chans])
            for i in range(len(data[chans[0]])):
                w.writerow([f"{t0 + i * dt:.7g}"] + [f"{data[c][i]:.5g}" for c in chans])


# ---------------------------------------------------------------- timer helper
def overlap(b, width, pulse="brake", period=None, ncycles=1, rng=None, hold_v=None, high_v=None,
            ripple=None, extra=()):
    """Hold the other input asserted, pulse `pulse` from healthy to asserted with a
    bus-triggered generator burst, and capture BSPD_FAULT from the pulse edge."""
    other = "current" if pulse == "brake" else "brake"
    low = b.H[pulse]
    high = b.A[pulse] if high_v is None else high_v
    hold = b.A[other] if hold_v is None else hold_v
    b.drive(**{other: hold, pulse: low})
    if ripple:
        b.gen.sine(b.gch[other], hold, ripple, b.c["noise"]["ripple_hz"])
    period = period or width + 0.05
    b.gen.pulse(b.gch[pulse], low, high, width, period, ncycles)
    b.sleep(0.3)
    rng = rng or max(1.0, period * ncycles + 0.5)
    mid = (low + high) / 2
    chans = [b.s_out, b.sch[pulse], *extra]
    cap = b.capture(b.sch[pulse], mid, "rise", rng, 0.1, b.gen.trigger, chans)
    b.gen.dc(b.gch[pulse], low)
    if ripple:
        b.gen.dc(b.gch[other], hold)
    b.sleep(0.1)
    if cap is None:
        raise TestError(f"Scope did not trigger on the {pulse} pulse; check generator burst and CH{b.sch[pulse]}")
    data, dt, t0 = cap
    out, inp = data[b.s_out], data[b.sch[pulse]]
    trip = an.edge_delay(out, dt, t0, b.out_state, "fall", 0.0)
    release = an.first_after(an.crossings(inp, dt, t0, mid, "fall"), 0.0)
    recover = an.edge_delay(out, dt, t0, b.out_state, "rise", trip) if trip is not None else None
    return {"trip": trip, "release": release, "recover": recover, "data": data, "dt": dt, "t0": t0}


def ms(x):
    return None if x is None else x * 1000


# ---------------------------------------------------------------- suites
def suite_preflight(b):
    if b.psu is not None and b.psu.any_on():
        raise SafetyError("A PSU output is ON. Turn every output off before starting.")
    for name, ch in b.gch.items():
        if b.five_faults:
            amps = b.source.prepare(ch)
            b.record(f"PSU CH{ch} ({name}) current limit", amps * 1000, 9, 11, "mA")
            continue
        gmax = b.s["gen_max_v"]
        b.gen.setup(ch, gmax)
        lim = b.gen.limits(ch)
        b.record(f"Generator CH{ch} ({name}) voltage limit", lim["high"], None, gmax + 0.01, "V",
                 note="limit enabled" if lim["enabled"] else "limit NOT enabled",
                 verdict=None if lim["enabled"] else FAIL)
        if b.gen.is_on(ch):
            raise SafetyError(f"Generator CH{ch} is still ON after setup")
    if b.psu is not None:
        b.psu.set_current_limit(b.s["ilim_first_a"])
        b.psu.set_ovp(b.s["ovp"])
        b.psu.set_voltage(0.0)
        st = b.psu.settings()
        b.psu.check("PSU setup")
        b.record("PSU OVP readback", st["ovp"], b.s["ovp"] - 0.1, b.s["ovp"] + 0.1, "V")
        b.record("PSU current limit readback", st["current"] * 1000, None, b.s["ilim_first_a"] * 1000 + 1, "mA")
    sc = b.c["scope"]
    b.scope.clear_errors()
    b.scope.setup_channel(b.s_out, *sc["range_output"])
    if not b.five_faults:
        b.scope.setup_channel(b.s_vin, *sc["range_vin"])
        for name in ("current", "brake"):
            b.scope.setup_channel(b.sch[name], *sc["range_input"])
        b.record("BSPD_FAULT with VIN off", b.out(), None, b.out_state, "V", note="must read LOW")


RES_POINTS = [("VIN", "J1-6 (VIN)"), ("5V", "C3 or C4 (5V)"), ("CURRENT_RAW", "J1-3 or TP4"),
              ("BRAKE_RAW", "J1-4 or TP8"), ("BSPD_FAULT", "J1-2"),
              ("VP-5V_REF", "R2's VP-side pad with the - lead on C5 (5V_REF) instead of GND")]


def suite_unpowered(b):
    if b.psu_on:
        raise SafetyError("Unpowered checks need VIN off")
    b.record_manual("Visual inspection", b.ask(
        "Phase 0 visual inspection: U4/U6/U8 pin-1 orientation, SOT-23 markings, diode and LED polarity, "
        "no solder bridges. Does the board pass?", "passfail"))
    if b.ask("Unplug the J1 bench harness from the board (board side probed directly).") == "skip":
        b.record("Resistance checks", verdict=SKIP, note="harness step skipped")
        return
    limits = b.c["resistance"]
    for net, where in RES_POINTS:
        answer = b.ask(f"DMM resistance: + lead on {where}" + ("" if "instead" in where else ", - lead on TP9 (GND)")
                       + ". Continue when probing.", probe={"dmm": net})
        if answer == "skip":
            b.record(f"{net} resistance", verdict=SKIP)
            continue
        lo, hi = limits[net]
        b.record(f"{net} resistance", b.dmm.ohms(), lo, None if math.isinf(hi) else hi, "Ω", soft=True,
                 note="reading depends on DMM polarity through D1/clamps" if net == "VIN" else "")
    b.ask("Reconnect the J1 bench harness (10 kΩ load on J1-2).")


def suite_power_up(b):
    s = b.s
    b.power_on(3.0, s["ilim_first_a"])
    for v in (3.0, 6.0, 9.0, 12.0):
        b.set_vin(v)
        b.sleep(0.5)
        b.record(f"VIN {v:g} V current, inputs open", b.psu.read_current() * 1000, 0, s["abort_ma"], "mA")
    b.record("Inputs open: fault, output LOW", b.out(), None, b.out_state, "V")
    i_fault = b.psu.read_current() * 1000
    b.healthy()
    b.sleep(0.5)
    b.record("Inputs 1.0 V / 1.0 V: healthy, output HIGH", b.out(), b.out_state, None, "V")
    i_ok = b.psu.read_current() * 1000
    idle = b.c["levels"]["idle_ma"]
    b.record("Idle current, healthy", i_ok, idle[1], idle[2], "mA", expected=idle[0])
    b.record("Idle current, fault state", i_fault, idle[1], idle[2] + 3, "mA")
    b.record("Fault minus healthy current", i_fault - i_ok, unit="mA", note="expected about +1-2 mA")
    b.power_off()

    def act():
        b.power_on(s["vin_nominal"], s["ilim_first_a"], settle=0.02)
        b.wait_vin_ok()
        b.healthy()

    cap = b.capture(b.s_vin, s["min_vin_for_inputs"], "rise", 1.0, 0.05, act, [b.s_out, b.s_vin])
    if cap is None:
        b.record("Power-up capture", verdict=FAIL, note="scope did not trigger on VIN")
        return
    data, dt, t0 = cap
    b.save_trace("power_up", data, dt, t0)
    rises = an.crossings(data[b.s_out], dt, t0, b.out_state, "rise")
    first = rises[0] if rises else None
    b.record("Power-up: output LOW until POR release", ms(first), b.c["timing"]["por_min_ms"], None, "ms",
             note="time from VIN edge to first output HIGH")
    b.record("Power-up: single clean LOW-to-HIGH edge", len(rises), 1, 1, "edges")


NODES = [("REF_HALF", "REF_HALF", "the R28/R29 junction (REF_HALF)"),
         ("I_LOW", "TP1", "TP1 (I_LOW)"), ("I_HIGH", "TP2", "TP2 (I_HIGH)"), ("I_THRESH", "TP3", "TP3 (I_THRESH)"),
         ("B_LOW", "TP5", "TP5 (B_LOW)"), ("B_HIGH", "TP6", "TP6 (B_HIGH)"), ("B_THRESH", "TP7", "TP7 (B_THRESH)")]


def line_regulation(b, net, limit, scale, unit):
    values = []
    for v in (11.0, 12.0, 14.0, min(16.0, b.s["vin_max"])):
        b.set_vin(v)
        b.sleep(0.5)
        values.append(b.dmm.volts())
    b.set_vin(b.s["vin_nominal"])
    b.record(f"{net} line regulation, VIN 11-16 V", (max(values) - min(values)) * scale, None, limit * scale, unit)


def suite_rails_thresholds(b):
    r = b.c["rails"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    if b.probe_dmm("5V_REF", "C5 (5V_REF)"):
        b.ref = b.dmm.volts()
        b.record("5V_REF", b.ref, r["v5_ref"][1], r["v5_ref"][2], "V", expected=r["v5_ref"][0])
        line_regulation(b, "5V_REF", r["ref_line_mv"] / 1000, 1000, "mV")
    if b.probe_dmm("5V", "C3 or C4 (5V)"):
        b.record("5V", b.dmm.volts(), r["v5"][1], r["v5"][2], "V", expected=r["v5"][0])
        line_regulation(b, "5V", r["v5_line_v"], 1, "V")
    note = f"limits scaled by 5V_REF {b.ref:.4f} V" if b.ref else "5V_REF not measured; nominal limits"
    for name, net, where in NODES:
        if b.probe_dmm(net, where):
            nom, lo, hi = an.scaled(b.c["nodes"][name], b.ref)
            b.record(name, b.dmm.volts(), lo, hi, "V", expected=nom, note=note)


def suite_supply_failsafe(b):
    t, s = b.c["timing"], b.s
    uv = t["uv_vin"]
    b.power_on()
    b.healthy()
    b.sleep(0.5)
    if not b.record("Healthy at 12 V before supply tests", b.out(), b.out_state, None, "V") == PASS:
        return
    trip, toggles, last = None, 0, True
    for v in an.frange(s["vin_nominal"], 10.5, 0.02):
        b.set_vin(v)
        b.sleep(0.05)
        high = b.is_high()
        toggles += high != last
        last = high
        if not high and trip is None:
            trip = b.psu.read_voltage()
    b.record("UV trip, falling VIN", trip, uv[1], uv[2], "V", expected=uv[0])
    release = None
    for v in an.frange(10.5, s["vin_nominal"], 0.02):
        b.set_vin(v)
        b.sleep(0.05)
        if release is None and b.is_high():
            release = b.psu.read_voltage()
    b.record("UV release, rising VIN", release, uv[1], uv[2] + 0.2, "V")
    if trip is not None and release is not None:
        b.record("UV hysteresis", (release - trip) * 1000, unit="mV", note="no hysteresis by design")
    b.record("Output transitions in falling sweep", toggles, unit="edges",
             note="more than 1 means chatter at the UV threshold" if toggles > 1 else "")

    floor = s["min_vin_for_inputs"]
    b.set_vin(floor)
    b.sleep(0.5)
    steps = an.frange(floor, s["vin_nominal"], 0.1) + an.frange(s["vin_nominal"], floor, 0.1)[1:]
    full = math.ceil(len(steps) * 0.1 * 1.25 + 2)

    def ramp():
        for v in steps:
            b.set_vin(v)
            b.sleep(0.1)

    cap = b.capture(b.s_vin, floor + 0.25, "rise", full, 0.5, ramp, [b.s_out, b.s_vin], peak=True)
    b.set_vin(s["vin_nominal"])
    if cap is None:
        b.record("Fail-safe ramp capture", verdict=FAIL, note="scope did not trigger on VIN")
    else:
        data, dt, t0 = cap
        b.save_trace("failsafe_ramp", data, dt, t0)
        count, lowest = an.high_while_below(data[b.s_vin], data[b.s_out], uv[1] - 0.2, b.out_state)
        b.record(f"Fail-safe ramp {floor:g}-12-{floor:g} V: HIGH samples below {uv[1] - 0.2:.1f} V", count, 0, 0,
                 "samples", note=f"lowest VIN while HIGH {lowest:.2f} V" if lowest else "peak-detect capture")
        b.record("Fail-safe ramp: output HIGH near 12 V", ms(an.high_duration(data[b.s_out], dt, b.out_state)),
                 1, None, "ms")
    b.set_vin(10.5)
    b.sleep(0.3)
    b.record("VIN 10.5 V with healthy inputs: output LOW", b.out(), None, b.out_state, "V")
    b.set_vin(s["vin_nominal"])
    b.sleep(0.3)
    b.power_off()
    b.record("VIN off: output LOW", b.out(), None, b.out_state, "V")

    sv = t["supervisor_5v"]
    if b.set_scope2("por", "POR_N (U3 pin 2)"):
        if b.probe_dmm("5V", "C3 or C4 (5V)"):
            b.power_on()
            b.sleep(0.5)
            found = None
            for v in an.frange(8.0, 4.5, 0.05):
                b.set_vin(v)
                b.sleep(0.1)
                if b.scope.level(b.s_vin) < 2.0:
                    found = (b.dmm.volts(), v)
                    break
            b.record("Supervisor trip: 5V when POR_N goes LOW", found[0] if found else None, sv[1], sv[2], "V",
                     expected=sv[0], note=f"at VIN {found[1]:.2f} V" if found else "POR_N never went LOW")
            b.power_off()
        b.set_scope2("vin", "VIN (J1-6)")


def find_edge(b, name, start, stop, settle, use_dmm):
    """Step `name` from start toward stop until BSPD_FAULT goes LOW. Coarse then fine.
    Returns (measured volts, setpoint) or None."""
    tr = b.c["trips"]
    coarse, fine = tr["coarse_step_v"], tr["fine_step_v"]
    direction = 1 if stop > start else -1
    prev = None
    for v in an.frange(start, stop, coarse):
        b.drive(**{name: v})
        b.sleep(settle)
        if not b.is_high():
            break
        prev = v
    else:
        return None
    if prev is None:
        return None
    b.drive(**{name: start})
    b.sleep(max(settle, 0.2))
    b.drive(**{name: prev})
    b.sleep(settle)
    for v in an.frange(prev, prev + direction * (coarse + 2 * fine), fine):
        b.drive(**{name: v})
        b.sleep(settle)
        if not b.is_high():
            return (b.dmm.volts() if use_dmm else v * LOAD_FACTOR), v
    return None


def find_release(b, name, start, stop, use_dmm, settle=0.05):
    for v in an.frange(start, stop, b.c["trips"]["fine_step_v"])[1:]:
        b.drive(**{name: v})
        b.sleep(settle)
        if b.is_high():
            return (b.dmm.volts() if use_dmm else v * LOAD_FACTOR), v
    return None


def suite_channel_thresholds(b):
    tr = b.c["trips"]
    gmax = b.s["gen_max_v"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    sc = b.ref_scale()
    for name, other, tp in (("current", "brake", "TP4"), ("brake", "current", "TP8")):
        use_dmm = b.probe_dmm(tp, f"{tp} ({name.upper()}_RAW)", record_skip=False)
        src = "DMM at " + tp if use_dmm else "generator setpoint x load factor"
        lf, on, hf = (tr[f"{name}_low_fault"][0], tr[f"{name}_on"][0], tr[f"{name}_high_fault"][0])
        plan = [("low fault", "low_fault", None, b.H[other], lf + 0.3, max(0.0, lf - 0.1), 0.05, 0.03),
                ("threshold on", "on", "off", b.A[other], on - 0.25, on + 0.25, 0.45, 0.15),
                ("high fault", "high_fault", None, b.H[other], hf - 0.35, min(gmax, hf + 0.4), 0.05, 0.03)]
        for label, key, rel_key, other_v, start, stop, settle, rel_span in plan:
            b.drive(**{other: other_v, name: start})
            b.sleep(0.5)
            if not b.is_high():
                b.record(f"{name} {label}", verdict=FAIL, note=f"output not HIGH at the {start:.3f} V start point")
                b.healthy()
                b.sleep(0.3)
                continue
            nom, tol = tr[f"{name}_{key}"]
            edge = find_edge(b, name, start, stop, settle, use_dmm)
            arrow = "falling" if stop < start else "rising"
            if edge is None:
                b.record(f"{name} {label} ({arrow})", None, (nom - tol) * sc, (nom + tol) * sc, "V",
                         expected=nom * sc, note=f"no trip between {start:.3f} and {stop:.3f} V")
                b.healthy()
                b.sleep(0.3)
                continue
            b.record(f"{name} {label} ({arrow})", edge[0], (nom - tol) * sc, (nom + tol) * sc, "V",
                     expected=nom * sc, note=src)
            back = start - edge[1]
            rel = find_release(b, name, edge[1], edge[1] + math.copysign(rel_span, back), use_dmm)
            if rel_key:
                rnom, rtol = tr[f"{name}_{rel_key}"]
                b.record(f"{name} threshold off ({'falling' if back < 0 else 'rising'})", rel[0] if rel else None,
                         (rnom - rtol) * sc, (rnom + rtol) * sc, "V", expected=rnom * sc, note=src)
            if rel:
                b.record(f"{name} {label} hysteresis", abs(edge[0] - rel[0]) * 1000, unit="mV")
            else:
                b.record(f"{name} {label} release", verdict=FAIL, note="output did not recover")
            b.healthy()
            b.sleep(0.3)


def suite_single_threshold_hold(b):
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    for name in ("current", "brake"):
        b.healthy()
        b.sleep(0.3)
        fired = b.watch(10.0, lambda: b.drive(**{name: b.A[name]}))
        b.record(f"{name} threshold alone for 10 s", "fault" if fired else "no fault",
                 verdict=FAIL if fired else PASS, note="must not fault")
        b.healthy()


def suite_wiring_faults(b):
    lat_hi = b.c["timing"]["fault_latency_ms"]
    gmax = b.s["gen_max_v"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    cases = []
    for name in ("current", "brake"):
        h = b.H[name]
        cases += [(f"{name} input open", name, h / 2, "fall", lambda n=name: b.open_input(n)),
                  (f"{name} shorted to GND", name, h / 2, "fall", lambda n=name: b.drive(**{n: 0.0})),
                  (f"{name} over-range ({gmax:g} V)", name, (h + gmax) / 2, "rise",
                   lambda n=name: b.drive(**{n: gmax}))]
    cases.append(("both inputs open", "current", b.H["current"] / 2, "fall",
                  lambda: (b.open_input("current"), b.open_input("brake"))))
    for test, trig, level, slope, action in cases:
        b.healthy()
        b.sleep(0.3)
        cap = b.capture(b.sch[trig], level, slope, 0.02, 0.005, action, [b.s_out])
        lat = None
        if cap:
            data, dt, t0 = cap
            lat = an.edge_delay(data[b.s_out], dt, t0, b.out_state, "fall", -0.001)
        b.record(f"{test}: fault latency", ms(max(0.0, lat)) if lat is not None else None, None, lat_hi, "ms")
        b.sleep(0.2)
        b.record(f"{test}: output LOW while applied", b.out(), None, b.out_state, "V")
        b.healthy()
        b.sleep(0.2)
        b.record(f"{test}: recovers without power cycle", b.out(), b.out_state, None, "V")

    b.open_input("brake")
    if b.ask("Optional: disconnect the generator lead from J1-4 and tie BRAKE_RAW to VIN (12 V). "
             "Continue while it is tied, or Skip.") == "continue":
        b.sleep(0.5)
        b.record("BRAKE_RAW tied to 12 V: output LOW", b.out(), None, b.out_state, "V")
        b.ask("Remove the tie and reconnect the generator lead to J1-4.")
    b.healthy()
    b.sleep(0.3)
    if b.ask("Optional: short J1-2 (BSPD_FAULT) to GND for 10 s, remove the short, then Continue. "
             "Skip to leave this out.") == "continue":
        b.sleep(0.3)
        b.record("Output recovers after 10 s short to GND", b.out(), b.out_state, None, "V")


def suite_timer(b):
    tm = b.c["timing"]["timer_ms"]
    rule = b.c["timing"]["rule_limit_ms"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    b.drive(current=b.A["current"])
    b.gen.pulse(b.gch["brake"], b.H["brake"], b.A["brake"], 0.2, 0.25, 1)
    b.sleep(0.3)
    idle = b.scope.level(b.sch["brake"])
    if b.record("Generator burst idle level (BRAKE)", idle, b.H["brake"] - 0.15, b.H["brake"] + 0.15, "V",
                note="burst must idle at the healthy level") != PASS:
        return
    b.gen.dc(b.gch["brake"], b.H["brake"])

    r = overlap(b, 1.0)
    b.save_trace("1s_overlap", r["data"], r["dt"], r["t0"])
    b.record("1 s overlap, current first: trip latency", ms(r["trip"]), tm[1], tm[2], "ms", expected=tm[0])
    b.record("1 s overlap: within EV.8.7.2 0.5 s", ms(r["trip"]), None, rule, "ms")
    rec = (r["recover"] - r["release"]) if r["recover"] is not None and r["release"] is not None else None
    b.record("Release: recovers (non-latching)", ms(rec), None, b.c["timing"]["recovery_ms"], "ms")

    r = overlap(b, 1.0, pulse="current")
    b.record("1 s overlap, brake first: trip latency from current step", ms(r["trip"]), tm[1], tm[2], "ms",
             expected=tm[0])

    r = overlap(b, 0.15)
    b.record("150 ms overlap", "no trip" if r["trip"] is None else f"trip {ms(r['trip']):.1f} ms",
             verdict=PASS if r["trip"] is None else FAIL)

    for w in (0.20, 0.23, 0.25, 0.27, 0.30):
        r = overlap(b, w)
        b.record(f"{w * 1000:.0f} ms overlap", "trip" if r["trip"] is not None else "no trip")

    edge = an.bisect_edge(lambda w: overlap(b, w)["trip"] is not None, 0.15, 0.45, 0.001)
    if edge is None:
        b.record("Trip edge (shortest overlap that trips)", None, tm[1], tm[2], "ms", note="no edge in 150-450 ms")
    else:
        b.timer_edge = sum(edge) / 2
        b.record("Trip edge (shortest overlap that trips)", b.timer_edge * 1000, tm[1], tm[2], "ms",
                 expected=tm[0], note="bisection to 1 ms")

    r = overlap(b, 0.2, period=0.25, ncycles=10, rng=3.0)
    b.record("200 ms on / 50 ms off x10", "no trip" if r["trip"] is None else "trip",
             verdict=PASS if r["trip"] is None else FAIL, note="C12 must reset in each gap")

    n = int(b.c["timing"]["repeats"])
    st = an.stats([ms(overlap(b, 1.0)["trip"]) for _ in range(n)])
    if st is None or st["n"] < n:
        b.record(f"Repeatability x{n}", verdict=FAIL, note="one or more overlaps did not trip")
    if st:
        b.record(f"Repeatability x{n}: mean latency", st["mean"], tm[1], tm[2], "ms")
        b.record(f"Repeatability x{n}: spread (max-min)", st["max"] - st["min"], None, 10.0, "ms", soft=True,
                 note=f"sigma {st['stdev']:.2f} ms")

    if b.set_scope2("timer", "C12 pad 1 (TIMER)"):
        r = overlap(b, 0.15, extra=(b.s_vin,))
        peak = max(r["data"][b.s_vin])
        b.record("TIMER peak after 150 ms overlap", peak, unit="V", expected=1.6)
        if 0 < peak < 5.0:
            b.record("Timer time constant from 150 ms peak", -150 / math.log(1 - peak / 5.0), unit="ms",
                     expected=390.0, note="assumes charge toward 5 V")
        b.set_scope2("vin", "VIN (J1-6)")


def suite_noise_robustness(b):
    nz, tm = b.c["noise"], b.c["timing"]["timer_ms"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)

    b.drive(brake=b.A["brake"], current=b.H["current"])
    b.gen.pulse(b.gch["current"], b.H["current"], b.A["current"], 0.099, 0.1, None)
    fired = b.watch(2.0)
    b.gen.dc(b.gch["current"], b.H["current"])
    b.healthy()
    b.record("1 ms current dips below threshold every 100 ms, brake held, 2 s",
             "trip" if fired else "no trip",
             note="each dip resets C12. EV.8.7.2 needs > 0.5 s continuous, so no trip is compliant; "
                  "judge whether real sensor noise could mask a fault")
    b.sleep(0.3)

    for held, pulsed in (("current", "brake"), ("brake", "current")):
        r = overlap(b, 1.0, pulse=pulsed, ripple=nz["ripple_vpp"])
        b.record(f"{nz['ripple_vpp']:g} Vpp {nz['ripple_hz']:g} Hz ripple on held {held}: trip latency",
                 ms(r["trip"]), tm[1], tm[2], "ms")

    b.healthy()
    b.sleep(0.3)

    def ripple():
        b.gen.sine(b.gch["current"], b.H["current"], nz["healthy_ripple_vpp"], nz["ripple_hz"])
        b.gen.sine(b.gch["brake"], b.H["brake"], nz["healthy_ripple_vpp"], nz["ripple_hz"] * 1.3)

    fired = b.watch(3.0, ripple)
    b.gen.dc(b.gch["current"], b.H["current"])
    b.gen.dc(b.gch["brake"], b.H["brake"])
    b.record(f"{nz['healthy_ripple_vpp']:g} Vpp ripple on healthy inputs, 3 s", "fault" if fired else "no fault",
             verdict=FAIL if fired else PASS)
    b.sleep(0.3)

    w = 0.8 * (b.timer_edge or tm[1] / 1000)
    res = an.bisect_edge(lambda g: overlap(b, w, period=w + g, ncycles=2, rng=2 * w + g + 0.6)["trip"] is not None,
                         0.0002, 0.05, 0.0002)
    label = f"Release gap that fully resets C12 (two {w * 1000:.0f} ms overlaps)"
    if res is None:
        r = overlap(b, w, period=w + 0.05, ncycles=2, rng=2 * w + 0.65)
        if r["trip"] is None:
            b.record(label, "< 0.2", unit="ms", verdict=PASS)
        else:
            b.record(label, "> 50", None, 50, "ms", verdict=FAIL, note="a 50 ms gap did not reset the timer")
    else:
        b.record(label, res[1] * 1000, None, 50.0, "ms", note="bisection to 0.2 ms")


def suite_output_stage(b):
    lv, t = b.c["levels"], b.c["timing"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    if b.probe_dmm("BSPD_FAULT", "J1-2 (BSPD_FAULT, 10 kΩ load fitted)"):
        b.record("Output HIGH into 10 kΩ", b.dmm.volts(), lv["out_high"][1], lv["out_high"][2], "V",
                 expected=lv["out_high"][0])
        b.open_input("current")
        b.sleep(0.2)
        b.record("Output LOW (fault)", b.dmm.volts(), None, lv["out_low_max_v"], "V")
        b.healthy()
        b.sleep(0.2)
    high = b.out()
    for slope, action in (("fall", lambda: b.open_input("current")), ("rise", b.healthy)):
        cap = b.capture(b.s_out, b.out_state, slope, 0.002, 0.0005, action, [b.s_out])
        edge = an.rise_fall_time(cap[0][b.s_out], cap[1], cap[2], 0.0, high, slope) if cap else None
        b.record(f"Output {slope} time 10-90 %", ms(edge), None, t["edge_ms"], "ms")
        b.sleep(0.2)
    b.record_manual("LEDs, healthy: green ON, red OFF", b.ask("Healthy now: is the green LED on and the red LED off?",
                                                              "passfail"))
    b.open_input("current")
    b.sleep(0.2)
    b.record_manual("LEDs, fault: red ON", b.ask("Fault now: is the red fault LED on?", "passfail"))
    b.healthy()
    b.sleep(0.3)

    b.drive(current=b.A["current"], brake=b.A["brake"])
    b.sleep(0.6)
    b.record("Both asserted: tripped", b.out(), None, b.out_state, "V")
    b.power_off()
    b.sleep(0.5)

    def act():
        b.power_on(settle=0.02)
        b.wait_vin_ok()
        b.drive(current=b.A["current"], brake=b.A["brake"])

    cap = b.capture(b.s_vin, b.s["min_vin_for_inputs"], "rise", 1.5, 0.05, act, [b.s_out, b.s_vin])
    b.sleep(0.3)
    b.record("Power cycle with both asserted: re-trips", b.out(), None, b.out_state, "V")
    if cap:
        data, dt, t0 = cap
        b.save_trace("power_cycle_asserted", data, dt, t0)
        b.record("HIGH window after power-up before re-trip", ms(an.high_duration(data[b.s_out], dt, b.out_state)),
                 unit="ms", note="POR releases before the timer re-expires; the relay board must not "
                                 "treat this window as healthy")


def suite_scenarios(b):
    s, uv, tm = b.s, b.c["timing"]["uv_vin"], b.c["timing"]["timer_ms"]
    gmax = b.s["gen_max_v"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)

    def state(i, br):
        for n, v in sorted((("current", i), ("brake", br)), key=lambda kv: kv[1] - b.cmd.get(kv[0], 0)):
            b.drive(**{n: v})

    def laps():
        for _ in range(int(b.c["scenarios"]["laps"])):
            state(3.5, 1.0)
            b.sleep(5)
            state(1.5, 1.0)
            b.sleep(3)
            state(1.0, 3.0)
            b.sleep(3)

    fired = b.watch(0.0, laps)
    state(1.0, 1.0)
    b.record("S1 normal laps", "fault" if fired else "no fault", verdict=FAIL if fired else PASS)
    b.sleep(0.3)

    r = overlap(b, 0.15, hold_v=3.5, high_v=3.0)
    b.record("S2 brief 150 ms overlap", "no trip" if r["trip"] is None else "trip",
             verdict=PASS if r["trip"] is None else FAIL)

    r = overlap(b, 2.0, hold_v=3.5, high_v=3.0)
    b.save_trace("S3", r["data"], r["dt"], r["t0"])
    b.record("S3 stuck throttle: trip after brake step", ms(r["trip"]), tm[1], tm[2], "ms")
    b.record("S3 stuck throttle: clears on brake release", "recovered" if r["recover"] else "stuck LOW",
             verdict=PASS if r["recover"] else FAIL)

    for test, name, run_v, bad_v, trig_level, slope, cond in (
            ("S4 current dropout 0.5 s", "current", 2.0, 0.0, 1.0, "fall", lambda v: v < 0.05),
            (f"S5 brake shorted high ({gmax:g} V) 1 s", "brake", 1.0, gmax, (1.0 + gmax) / 2, "rise",
             lambda v: v > 5.5)):
        state(2.0, 1.0)
        b.sleep(0.3)
        hold = 0.5 if name == "current" else 1.0

        def act(n=name, bad=bad_v, ok=run_v, h=hold):
            b.drive(**{n: bad})
            b.sleep(h)
            b.drive(**{n: ok})

        cap = b.capture(b.sch[name], trig_level, slope, hold + 1.0, 0.2, act, [b.s_out, b.sch[name]])
        cov = None
        if cap:
            data, dt, _ = cap
            cov = an.low_coverage([cond(v) for v in data[b.sch[name]]], data[b.s_out], b.out_state)
        b.record(f"{test}: output LOW throughout", None if cov is None else cov * 100, 99.0, None, "%")
        b.sleep(0.3)
        b.record(f"{test}: recovers", b.out(), b.out_state, None, "V")

    trip = None
    for v in an.frange(12.6, 10.8, 0.02):
        b.set_vin(v)
        b.sleep(0.05)
        if not b.is_high():
            trip = b.psu.read_voltage()
            break
    b.record("S6 low GLV battery ramp 12.6-10.8 V: trip VIN", trip, uv[1], uv[2], "V")
    b.set_vin(s["vin_nominal"])
    b.sleep(0.5)

    def dip():
        b.set_vin(8.0)
        b.sleep(0.1)
        b.set_vin(s["vin_nominal"])

    cap = b.capture(b.s_vin, 11.0, "fall", 1.0, 0.1, dip, [b.s_out, b.s_vin])
    if cap:
        data, dt, t0 = cap
        b.save_trace("S7", data, dt, t0)
        vin = data[b.s_vin]
        count, _ = an.high_while_below(vin, data[b.s_out], uv[1] - 0.2, b.out_state)
        b.record("S7 dip to 8 V for 100 ms: HIGH samples during dip", count, 0, 0, "samples")
        b.record("S7 measured dip below 11 V", sum(dt for v in vin if v < 11.0) * 1000, unit="ms")
        lowest = min(vin)
        b.record("S7 lowest VIN", lowest, None, uv[1], "V", soft=True,
                 note="PSU must pull VIN below the UV trip or the dip test is inconclusive")
    else:
        b.record("S7 capture", verdict=FAIL, note="scope did not trigger on VIN")
    b.sleep(0.5)
    b.record("S7 recovers after dip", b.out(), b.out_state, None, "V")

    b.set_vin(11.3)
    b.sleep(0.5)
    if b.is_high():
        r = overlap(b, 2.0, hold_v=3.5, high_v=3.0)
        b.record("S8 stuck throttle at VIN 11.3 V", ms(r["trip"]), tm[1], tm[2], "ms")
    else:
        b.record("S8 stuck throttle at VIN 11.3 V", verdict=REVIEW,
                 note="board not healthy at 11.3 V (UV trip above 11.3 V on this board)")
    b.set_vin(s["vin_nominal"])


def suite_current_draw(b):
    idle, s = b.c["levels"]["idle_ma"], b.s
    b.power_on()
    for v in (11.0, 12.0, min(16.0, s["vin_max"])):
        b.set_vin(v)
        b.healthy()
        b.sleep(0.5)
        i_h = b.psu.read_current() * 1000
        b.open_input("current")
        b.sleep(0.3)
        i_f = b.psu.read_current() * 1000
        b.drive(current=b.A["current"], brake=b.A["brake"])
        b.sleep(0.6)
        i_t = b.psu.read_current() * 1000
        if v == 12.0:
            b.record("VIN 12 V healthy", i_h, idle[1], idle[2], "mA", expected=idle[0])
        else:
            b.record(f"VIN {v:g} V healthy inputs", i_h, None, s["abort_ma"], "mA",
                     note="UV fault state at 11 V" if v < 11.1 else "")
        b.record(f"VIN {v:g} V fault (current open)", i_f, None, s["abort_ma"], "mA")
        b.record(f"VIN {v:g} V tripped (both asserted)", i_t, None, s["abort_ma"], "mA")
    b.set_vin(s["vin_nominal"])


def suite_post_checks(b):
    for test, text in (
            ("30 min at 16 V, fault state: U1 < +20 °C, rest near ambient",
             "Thermal soak (run separately): 30 min at VIN 16 V in the fault state. Was U1 below +20 °C rise with "
             "everything else near ambient, and 5V_REF and the timer unchanged when warm?"),
            ("Relay board: brake step to shutdown open < 500 ms (target < 400 ms)",
             "With the real relay board: was the total time from the brake step to the shutdown circuit opening "
             "below 500 ms (target below 400 ms)?"),
            ("Relay board latches and handles the power-up LOW",
             "Does the relay board latch on BSPD LOW, clear only on its manual reset, and handle the power-up LOW "
             "as intended?"),
            ("Harness unplugged: relay side reads LOW",
             "With the BSPD harness unplugged, does the relay board input read LOW (fault)?")):
        b.record_manual(test, b.ask(text, "passfail"))


def suite_soak(b, minutes):
    tm = b.c["timing"]["timer_ms"]
    b.power_on()
    b.healthy()
    b.sleep(0.3)
    end = b.now() + minutes * 60
    s3 = trips = spurious = 0
    latencies = []

    def lap():
        for i, br, dwell in ((3.5, 1.0, 5), (1.5, 1.0, 3), (1.0, 3.0, 3)):
            for n, v in sorted((("current", i), ("brake", br)), key=lambda kv: kv[1] - b.cmd.get(kv[0], 0)):
                b.drive(**{n: v})
            b.sleep(dwell)

    while b.now() < end:
        spurious += b.watch(0.0, lap)
        b.healthy()
        r = overlap(b, 2.0, hold_v=3.5, high_v=3.0)
        s3 += 1
        trips += r["trip"] is not None
        latencies.append(ms(r["trip"]))
    b.record(f"Soak {minutes:g} min: S3 trips / S3 cycles", trips, s3, s3, "trips")
    b.record("Soak: spurious trips during S1 laps", spurious, 0, 0, "trips")
    st = an.stats(latencies)
    if st:
        b.record("Soak: S3 latency range", f"{st['min']:.1f}-{st['max']:.1f}", unit="ms",
                 verdict=PASS if tm[1] <= st["min"] and st["max"] <= tm[2] else FAIL)


SUITES = [
    ("preflight", "Preflight: instruments, limits, outputs off", suite_preflight),
    ("unpowered", "Phase 0: visual and resistance checks", suite_unpowered),
    ("power_up", "Phase 1: first power-up", suite_power_up),
    ("rails_thresholds", "Phase 2: rails and threshold nodes", suite_rails_thresholds),
    ("supply_failsafe", "Phase 2/5: undervoltage, fail-safe ramp, supervisor", suite_supply_failsafe),
    ("channel_thresholds", "Phase 3: sensor trip points and hysteresis", suite_channel_thresholds),
    ("single_threshold_hold", "Phase 3: one threshold held for 10 s", suite_single_threshold_hold),
    ("wiring_faults", "Phase 3: wiring faults (EV.8.7.3)", suite_wiring_faults),
    ("timer", "Phase 4: timer (EV.8.7.2)", suite_timer),
    ("noise_robustness", "Noise robustness", suite_noise_robustness),
    ("output_stage", "Phase 5: output stage and fail-safe", suite_output_stage),
    ("scenarios", "Phase 6: scripted scenarios S1-S8", suite_scenarios),
    ("current_draw", "Phase 7: current draw table", suite_current_draw),
    ("post_checks", "Phase 7: manual system checks", suite_post_checks),
    ("soak", "Phase 7: soak (S1 + S3 loop)", None),
]
SUITE_NAMES = [s[0] for s in SUITES]
DEFAULT_SUITES = [n for n in SUITE_NAMES if n != "soak"]


# ---------------------------------------------------------------- profile
def load_profile(path):
    with Path(path).open("rb") as stream:
        return tomllib.load(stream)


def validate(cfg, simulate, five_faults=False):
    s, ins, sc, lv = cfg["safety"], cfg["instruments"], cfg["scope"], cfg["levels"]
    problems = []
    if not five_faults and not 5.6 <= s["gen_max_v"] <= 10.0:
        problems.append("gen_max_v between 5.6 V (brake high fault) and 10 V")
    if not 0 < s["ilim_first_a"] <= s["ilim_a"] <= 0.1:
        problems.append("ilim_first_a <= ilim_a <= 0.1 A")
    if not s["vin_nominal"] <= s["vin_max"] <= 16.0:
        problems.append("vin_nominal <= vin_max <= 16 V")
    if not s["vin_max"] < s["ovp"] <= 16.5:
        problems.append("vin_max < ovp <= 16.5 V")
    if not 5.0 <= s["min_vin_for_inputs"] <= 10.0:
        problems.append("min_vin_for_inputs between 5 and 10 V")
    if s["abort_ma"] > s["ilim_a"] * 1000:
        problems.append("abort_ma must not exceed ilim_a")
    if ins["vin_channel"] not in (2, 3):
        problems.append("vin_channel must be EDU36311A CH2 or CH3 (30 V outputs)")
    if five_faults and ins["vin_channel"] != 2:
        problems.append("five-fault VIN must use PSU CH2 (brake uses CH1 and current uses CH3)")
    if not five_faults and {ins["current_channel"], ins["brake_channel"]} != {1, 2}:
        problems.append("current_channel and brake_channel must be generator CH1 and CH2")
    if not five_faults and sorted((sc["output"], sc["vin"], sc["brake"], sc["current"])) != [1, 2, 3, 4]:
        problems.append("scope output/vin/brake/current must be channels 1-4, each once")
    maximum = 5.55 if five_faults else s["gen_max_v"]
    for name in ("current", "brake"):
        if not 0 < lv[f"healthy_{name}"] < lv[f"asserted_{name}"] < maximum:
            problems.append(f"healthy_{name} < asserted_{name} < {maximum:g} V")
    if not simulate:
        required = ["psu", "scope"] if five_faults else ["psu", "gen", "dmm", "scope"]
        addresses = [ins[k] for k in required]
        if not all(addresses):
            problems.append(f"Fill in VISA addresses for {', '.join(required)} (python bspd_bench.py --list)")
        elif len(set(a.upper() for a in addresses)) != len(required):
            problems.append("instrument addresses must all differ")
    if problems:
        raise ValueError("Bench profile: " + "; ".join(problems))


# ---------------------------------------------------------------- entry points
def connect(stack, cfg, five_faults=False):
    import pyvisa
    from bspd_instruments import Dmm, Gen, Psu, Scope, SensorSupply, open_visa

    ins = cfg["instruments"]
    rm = pyvisa.ResourceManager(ins["visa_backend"])
    stack.callback(rm.close)
    scope = Scope(open_visa(stack, rm, "Scope", ins["scope"], 30000))
    scope_id = scope.identify()
    supply = open_visa(stack, rm, "PSU", ins["psu"])
    if five_faults:
        source = SensorSupply(supply)
        return Psu(supply, 2), source, None, scope, {"PSU": source.idn, "Scope": scope_id}
    psu = Psu(supply, ins["vin_channel"])
    gen = Gen(open_visa(stack, rm, "Generator", ins["gen"]))
    dmm = Dmm(open_visa(stack, rm, "DMM", ins["dmm"], 15000))
    ids = {"Scope": scope_id, "PSU": psu.identify(), "Generator": gen.identify(), "DMM": dmm.identify()}
    return psu, gen, dmm, scope, ids


def simulated(faults, five_faults=False):
    from bspd_sim import SimBoard, SimDmm, SimGen, SimPsu, SimScope, SimSensorSupply, VirtualClock

    board = SimBoard(faults)
    if five_faults:
        source = SimSensorSupply(board)
        board.apply_probe({"scope2": "out"})
        return SimPsu(board), source, None, SimScope(board), {"PSU": "EDU36311A (sim)", "Scope": "DSOX1204G (sim)"}, VirtualClock(board), board
    psu = SimPsu(board)
    gen, scope = SimGen(board), SimScope(board)
    dmm = None if five_faults else SimDmm(board)
    ids = {"Generator": gen.identify(), "Scope": scope.identify()}
    if psu is not None:
        ids["PSU"] = psu.identify()
    if dmm is not None:
        ids["DMM"] = dmm.identify()
    return psu, gen, dmm, scope, ids, VirtualClock(board), board


def run(args):
    profile = Path(args.run or args.check_bench)
    cfg = load_profile(profile)
    validate(cfg, args.simulate, five_faults=args.five_faults)
    if args.check_bench:
        selected = ["preflight"]
    elif args.five_faults:
        selected = ["preflight", "five_faults"]
    else:
        selected = [s.strip() for s in args.suite.split(",")] if args.suite else list(DEFAULT_SUITES)
        unknown = [s for s in selected if s not in SUITE_NAMES]
        if unknown:
            raise ValueError(f"Unknown suite(s) {', '.join(unknown)}. Choose from {', '.join(SUITE_NAMES)}")
        if args.soak and "soak" not in selected:
            selected.append("soak")
        if "soak" in selected and not args.soak:
            raise ValueError("The soak suite needs --soak MINUTES")
        if "preflight" in selected:
            selected.remove("preflight")
        selected.insert(0, "preflight")
    ui = UI(args.events, args.yes)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    outdir = Path(args.out) if args.out else profile.resolve().parent / "runs" / (stamp + ("_sim" if args.simulate else ""))
    outdir.mkdir(parents=True, exist_ok=bool(args.out))
    titles = {n: t for n, t, _ in SUITES}
    funcs = {n: f for n, _, f in SUITES}
    if args.five_faults:
        from bspd_five_faults import run_five_faults
        titles["five_faults"] = "Five BSPD fault modes"
        funcs["five_faults"] = run_five_faults
    code, aborted, board = 1, None, None
    with ExitStack() as stack:
        if args.simulate:
            psu, gen, dmm, scope, ids, clock, board = simulated(args.sim_fault or [], five_faults=args.five_faults)
        else:
            lockpath = Path(tempfile.gettempdir()) / "bspd-bench.lock"
            try:
                lockpath.open("x").close()
            except FileExistsError:
                raise RuntimeError(f"Bench already locked: {lockpath}. After a crash, check the bench is "
                                   "de-energised before deleting the lock.")
            stack.callback(lockpath.unlink)
            psu, gen, dmm, scope, ids = connect(stack, cfg, five_faults=args.five_faults)
            clock = RealClock()
        for name, idn in ids.items():
            ui.log(f"{name}: {idn}")
        rec = Recorder(outdir, ui)
        stack.callback(rec.close)
        b = Bench(cfg, ui, rec, psu, gen, dmm, scope, clock, outdir, board, five_faults=args.five_faults)
        ui.emit("start", suites=selected, outdir=str(outdir), simulate=bool(args.simulate))
        try:
            for name in selected:
                ui.suite(name, titles[name])
                b.suite = name
                try:
                    if name == "soak":
                        suite_soak(b, args.soak)
                    else:
                        funcs[name](b)
                        if args.five_faults and name == "preflight" and FAIL in rec.verdicts():
                            raise SafetyError("Preflight failed with outputs off")
                except (SafetyError, AbortRun, KeyboardInterrupt):
                    raise
                except Exception as exc:
                    if name == "preflight":
                        raise
                    b.record("Suite error", verdict=FAIL, note=str(exc))
                    ui.log(traceback.format_exc())
                finally:
                    b.power_off()
            code = an.exit_code(rec.verdicts())
        except KeyboardInterrupt:
            aborted = "Stopped by operator"
        except Exception as exc:
            aborted = f"{type(exc).__name__}: {exc}"
        finally:
            errors = b.safe_shutdown()
            b.suite = "run"
            if aborted:
                b.record("ABORT", verdict=FAIL, note=aborted)
                code = 1
            if errors:
                b.record("SHUTDOWN ERROR", verdict=FAIL,
                         note="Could not confirm shutdown. Isolate the bench. " + "; ".join(errors))
                code = 1
            meta = {"Run": stamp, "Mode": "SIMULATED (no hardware)" if args.simulate else "hardware",
                    "Profile": str(profile), "Suites": ", ".join(selected),
                    **{f"{k} ID": v for k, v in ids.items()}}
            if args.sim_fault:
                meta["Simulated faults"] = ", ".join(args.sim_fault)
            rec.report(meta, code)
    ui.done(code, {0: "PASS", 1: "FAIL", 2: "REVIEW"}[code], outdir)
    return code


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="show VISA resources")
    mode.add_argument("--identify", type=Path, metavar="PROFILE", help="query instrument identities only")
    mode.add_argument("--init", action="store_true", help="write bspd_bench.toml beside this script")
    mode.add_argument("--check-bench", type=Path, metavar="PROFILE", help="preflight with all outputs off")
    mode.add_argument("--run", type=Path, metavar="PROFILE", help="run test suites")
    mode.add_argument("--list-suites", action="store_true", help="print the suite names and titles")
    p.add_argument("--five-faults", action="store_true", help="PSU sensor outputs (brake CH1, current CH3) and scope CH2")
    p.add_argument("--suite", help="comma-separated suites (default: all except soak)")
    p.add_argument("--soak", type=float, metavar="MINUTES", help="add the S1+S3 soak loop")
    p.add_argument("--simulate", action="store_true", help="use the simulated board and instruments")
    p.add_argument("--sim-fault", action="append", help="simulated board defect (slow_timer, no_uv, stuck_brake)")
    p.add_argument("--yes", action="store_true", help="auto-answer prompts (simulation only)")
    p.add_argument("--events", action="store_true", help="JSON-lines output for the GUI")
    p.add_argument("--out", help="results folder (default runs/<UTC stamp>)")
    p.add_argument("--visa-backend", default="@py")
    args = p.parse_args(argv)

    if args.five_faults and (args.suite or args.soak or not (args.run or args.check_bench)):
        p.error("--five-faults requires --run or --check-bench and cannot be combined with --suite or --soak")
    if args.yes and not args.simulate:
        p.error("--yes is only allowed with --simulate; real prompts need an operator")
    if args.sim_fault and not args.simulate:
        p.error("--sim-fault needs --simulate")
    if args.list_suites:
        print(json.dumps([{"name": n, "title": t} for n, t, _ in SUITES]))
        return 0
    if args.init:
        path = HERE / "bspd_bench.toml"
        if path.exists():
            print(f"{path} already exists; not overwritten")
        else:
            path.write_text(DEFAULT_PROFILE, encoding="utf-8")
            print(f"Wrote {path}. Fill in the instrument addresses.")
        return 0
    if args.list:
        import pyvisa
        rm = pyvisa.ResourceManager(args.visa_backend)
        for resource in rm.list_resources():
            print(resource)
        rm.close()
        return 0
    if args.identify:
        cfg = load_profile(args.identify)
        with ExitStack() as stack:
            *_, ids = connect(stack, cfg)
        for name, idn in ids.items():
            print(f"{name}: {idn}")
        return 0

    def interrupt(signum, frame):
        raise KeyboardInterrupt(f"signal {signum}")

    signal.signal(signal.SIGTERM, interrupt)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, interrupt)
    return run(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("BSPD bench: stopped")
    except Exception as error:
        sys.exit(f"BSPD bench error: {error}")
