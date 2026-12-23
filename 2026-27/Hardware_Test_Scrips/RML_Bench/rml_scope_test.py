#!/usr/bin/env python3
"""Measure RML timing manually or run the 2026 automated HV sweep.

Install pyvisa and pyvisa-py. For native USB with @py, add pyusb and
libusb-package. For a USB-to-serial adapter, add pyserial and use the baud
rate configured on the Chroma's serial interface. @ivi can use an installed
vendor VISA backend.

Keep the board on its externally supplied, current-limited 12 V rail. Use an
approved HV fixture and an appropriately referenced probe on the GLV lamp
output. Set the scope probe attenuation and vertical range for that signal.
Manual mode reads the Chroma. --auto commands the HV source. Run --init-auto
once to create a bench profile and macOS launcher. Fill in your validated
transport, fixture limits and instrument commands. Use an attended, enclosed
bench with independent output isolation and discharge on loss of PC control.
Verify absence of voltage at the fixture before access.

Example (replace instrument addresses with those from --list):
  python rml_scope_test.py --chroma-usb 'USB0::...::INSTR' \
      --scope 'USB0::...::INSTR' --channel 1 --active low --csv rml.csv

Use --identify with the same addresses to query instrument identities only.
Use --captures for multiple readings at a stable point. For another HV point,
set it at the bench and run the script again. CSV output appends to the file.
"""

import argparse
from contextlib import ExitStack
import csv
from datetime import datetime, timezone
import math
from pathlib import Path
import sys
import shlex
import re
import time
import signal
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor


def instrument_call(label, operation, command, **kwargs):
    try:
        return operation(command, **kwargs)
    except Exception as exc:
        raise RuntimeError(f"{label} {command}: {exc}") from exc


class ScopeConnection:
    def __init__(self, instrument):
        self.instrument = instrument

    def write(self, command):
        return instrument_call("Scope write", self.instrument.write, command)

    def query(self, command):
        return instrument_call("Scope query", self.instrument.query, command)

    def query_binary_values(self, command, **kwargs):
        return instrument_call("Scope waveform query", self.instrument.query_binary_values, command, **kwargs)


def visa_instrument(stack, manager, address, timeout_ms):
    instrument = instrument_call("Open VISA resource", manager.open_resource, address)
    stack.callback(instrument.close)
    instrument.timeout = timeout_ms
    instrument.read_termination = "\n"
    instrument.write_termination = "\n"
    return instrument


def serial_connection(stack, port, baud):
    import serial

    connection = stack.enter_context(
        serial.Serial(port, baudrate=baud, timeout=3, write_timeout=3)
    )
    connection.reset_input_buffer()

    def write(command):
        connection.write((command + "\n").encode("ascii"))

    def query(command):
        write(command)
        reply = connection.read_until(b"\n", size=256)
        if not reply.endswith(b"\n"):
            raise RuntimeError(f"Incomplete Chroma serial reply to {command}")
        return reply.decode("ascii").strip()

    return query, write


CHROMA_MODELS = ("62050E-600", "62050E-600P")


def identify(query, *models):
    identity = query("*IDN?").strip()
    fields = [field.strip().upper() for field in identity.split(",")]
    if len(fields) < 2 or fields[1] not in (model.upper() for model in models):
        raise RuntimeError(f"Expected {' or '.join(models)}, got {identity!r}")
    return identity


def reading(reply, label, minimum, maximum):
    value = float(reply)
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"Invalid {label}: {reply.strip()!r}")
    return value


def check_scope(scope, stage="scope operation"):
    error = scope.query(":SYST:ERR?").strip()
    if int(error.split(",", 1)[0]) != 0:
        raise RuntimeError(f"Scope SCPI error after {stage}: {error}")


def capture(chroma_query, scope, channel, active, max_hv_drift):
    hv_before = reading(chroma_query("MEAS:VOLT?"), "Chroma voltage", 0, 600)
    source = f"CHAN{channel}"
    scope.write(f":DIG {source}")
    if scope.query("*OPC?").strip() != "1":
        raise RuntimeError("Scope acquisition did not complete")

    # A pulse width and a period in seconds avoid duty-cycle unit ambiguity.
    period_reply = scope.query(f":MEAS:PER? {source}")
    width_command = "NWID" if active == "low" else "PWID"
    width_reply = scope.query(f":MEAS:{width_command}? {source}")
    check_scope(scope)
    hv_after = reading(chroma_query("MEAS:VOLT?"), "Chroma voltage", 0, 600)
    if abs(hv_after - hv_before) > max_hv_drift:
        raise RuntimeError(f"Chroma voltage changed from {hv_before:g} to {hv_after:g} V")

    # Values larger than the capture window include the scope's invalid-result sentinel.
    try:
        period = reading(period_reply, "RML period", 1e-9, 10)
        width = reading(width_reply, "lamp-on pulse width", 1e-9, period)
        if width == period:
            raise ValueError("No lamp-off interval in capture")
    except ValueError as error:
        raise ValueError(f"No valid RML timing. Check the waveform and vertical settings. {error}") from error

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chroma_v_before": hv_before,
        "chroma_v_after": hv_after,
        "frequency_hz": 1 / period,
        "lamp_on_duty_pct": 100 * width / period,
        "scope_channel": channel,
        "lamp_active_level": active,
    }


def list_ports(manager):
    for resource in manager.list_resources():
        print(f"VISA: {resource}")
    try:
        from serial.tools.list_ports import comports
    except ImportError:
        return
    for port in comports():
        print(f"Serial: {port.device} ({port.description})")


AUTO_PROFILE = """# Set fixture-specific values once, then double-click Run RML Test.command.
# Values of zero or blank strings below require configuration.
scope = "USB0::0x2A8D::0x0396::CN61307121::0::INSTR"
chroma_usb = ""       # From --list, or use chroma_serial with baud
chroma_serial = ""
baud = 0
channel = 0
active = ""           # low or high, for the probed signal
fixture_max_v = 0.0   # Lowest applicable voltage rating in the bench setup
ovp_v = 0.0           # Reviewed hardware overvoltage trip
current_limit_a = 0.0 # Reviewed protection limit for the DUT and fixture
hv_uncertainty_v = 0.0 # Total bound, including readback accuracy and wiring
duty_tolerance_pp = 0.0 # Team band about 50%; zero means report for review
points_v = [0, 10, 20, 30, 40, 50, 55, 59, 60, 61, 65, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200, 210, 220, 230, 240, 250, 260, 270, 280, 290, 300, 310, 320, 330, 340, 350, 360, 370, 380, 390, 400, 404, 400, 390, 380, 370, 360, 350, 340, 330, 320, 310, 300, 290, 280, 270, 260, 250, 240, 230, 220, 210, 200, 190, 180, 170, 160, 150, 140, 130, 120, 110, 100, 90, 80, 70, 65, 61, 60, 59, 55, 50, 40, 30, 20, 10, 0]
step_interval_s = 3.0
settle_band_v = 0.5
settle_seconds = 0.1
lamp_low_v = 3.0
lamp_high_v = 9.0
# Confirm these SCPI headers against the actual 62050E-600 before use.
# The program checks the error queue and reads back limits before enable.
[commands]
voltage = "SOUR:VOLT"
current = "SOUR:CURR"
ovp = "SOUR:VOLT:PROT"
output = "OUTP"
read_voltage = "MEAS:VOLT?"
read_current = "MEAS:CURR?"
error = "SYST:ERR?"
"""


def init_auto():
    script = Path(__file__).resolve()
    profile = script.with_name("rml_bench.toml")
    launcher = script.with_name("Run RML Test.command")
    if not profile.exists():
        with profile.open("x") as stream:
            stream.write(AUTO_PROFILE)
    if not launcher.exists():
        with launcher.open("x") as stream:
            stream.write("#!/bin/sh\n" + 'cd "$(dirname "$0")" || exit 1\n'
                         + "python_bin=" + shlex.quote(sys.executable) + "\n"
                         + 'if [ -x .venv/bin/python ]; then python_bin=.venv/bin/python; fi\n'
                         + '"$python_bin" rml_scope_test.py --auto rml_bench.toml\n'
                         + 'status=$?\nprintf "\\nExit code %s. Press Return to close." "$status"\n'
                         + 'read -r response\nexit "$status"\n')
        launcher.chmod(0o755)
    print(f"Configure {profile}, then open {launcher}")


def validate_profile(c):
    def finite(key, lo, hi):
        value = c[key]
        if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
            raise ValueError(f"Check {key} in the bench profile")

    for key, lo, hi in (("fixture_max_v", 1, 600), ("current_limit_a", 1e-6, 10),
                        ("ovp_v", 1, 600), ("hv_uncertainty_v", 1e-6, 60),
                        ("settle_band_v", 0.001, 5), ("settle_seconds", 0.1, 60),
                        ("duty_tolerance_pp", 0, 49.9), ("lamp_low_v", -20, 20),
                        ("lamp_high_v", -20, 20)):
        finite(key, lo, hi)
    for name in ("output", "current", "voltage", "ovp", "read_current", "read_voltage", "error"):
        header = c["commands"][name]
        is_query = name in ("read_current", "read_voltage", "error")
        if not re.fullmatch(r":?[a-zA-Z][a-zA-Z0-9:]*[?]?", header) or header.endswith("?") != is_query:
            raise ValueError(f"Invalid single SCPI header for {name}")
    if "step_interval_s" in c:
        finite("step_interval_s", 2, 3)
    points = c["points_v"]
    if not points or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in points):
        raise ValueError("Invalid points_v")
    if points[0] != 0 or points[-1] != 0 or not 60 + c["hv_uncertainty_v"] + c["settle_band_v"] < max(points) < c["ovp_v"] <= c["fixture_max_v"]:
        raise ValueError("Start/end at 0 V and include a conclusive point above 60 V within the fixture and OVP limits")
    if c["channel"] not in (1, 2, 3, 4) or c["active"] not in ("high", "low") or c["lamp_low_v"] >= c["lamp_high_v"]:
        raise ValueError("Configure the scope channel, polarity and logic levels")
    if bool(c["chroma_usb"]) == bool(c["chroma_serial"]) or not c["scope"]:
        raise ValueError("Configure the scope and exactly one Chroma connection")
    if c["chroma_usb"] and not c["chroma_usb"].upper().startswith("USB"):
        raise ValueError("Expected a USB VISA address for the Chroma")
    if c["chroma_serial"] and not (type(c["baud"]) is int and c["baud"] > 0):
        raise ValueError("Configure the serial baud rate")


def get_trace(scope, channel, span=10, configure=False):
    src = f"CHAN{channel}"
    scope.write(f":DIG {src}")
    if scope.query("*OPC?").strip() != "1":
        raise RuntimeError("Scope acquisition incomplete")
    check_scope(scope, f":DIG {src} / *OPC?")
    if configure:
        for command in (f":WAV:SOUR {src}", ":WAV:FORM BYTE", ":WAV:UNS 1",
                        ":WAV:POIN:MODE RAW", ":WAV:POIN 10000"):
            scope.write(command)
            check_scope(scope, command)
    preamble = scope.query(":WAV:PRE?")
    check_scope(scope, ":WAV:PRE?")
    p = list(map(float, preamble.split(",")))
    raw = scope.query_binary_values(":WAV:DATA?", datatype="B", container=bytes)
    check_scope(scope, ":WAV:DATA?")
    if (len(p) != 10 or not all(map(math.isfinite, p)) or p[:2] != [0, 0]
            or p[2] != len(raw) or not 0 < p[4] <= 0.01 or p[7] <= 0
            or not 0.9 * span <= len(raw) * p[4] <= 1.1 * span or min(raw) <= 1 or max(raw) >= 254):
        raise RuntimeError("Invalid, clipped or short waveform; check probe and vertical range")
    return [(code - p[9]) * p[7] + p[8] for code in raw], p[4]


def measure_trace(samples, dt, c):
    lo, hi = c["lamp_low_v"], c["lamp_high_v"]
    low, high = min(samples), max(samples)
    low_is_on = c["active"] == "low"
    if high <= lo:
        return ("ON" if low_is_on else "OFF"), [], []
    if low >= hi:
        return ("OFF" if low_is_on else "ON"), [], []
    if low > lo or high < hi:
        return "AMBIGUOUS", [], []
    # Confirm each edge at the opposite rail, timestamp it at the common midpoint.
    mid = (hi + lo) / 2
    state = None
    edges = []
    crossing = None
    for i, v in enumerate(samples):
        if i and (samples[i-1] < mid <= v or samples[i-1] > mid >= v):
            crossing = i - 1 + (mid - samples[i-1]) / (v - samples[i-1])
        rail = False if v <= lo else True if v >= hi else None
        if rail is not None and rail != state:
            if state is not None:
                edges.append((crossing * dt, rail != low_is_on))
            state = rail
    cycles = []
    for (start, on), (fall, _), (end, _) in zip(edges, edges[1:], edges[2:]):
        if on:
            cycles.append((1 / (end-start), 100 * (fall-start) / (end-start)))
    minimum_cycles = 1 if "step_interval_s" in c else 3
    if (len(cycles) < minimum_cycles or edges[0][0] > 0.5 or len(samples)*dt - edges[-1][0] > 0.5
            or any(b[0] - a[0] > 0.5 for a, b in zip(edges, edges[1:]))):
        return "IRREGULAR", [], []
    return "FLASH", [f for f, _ in cycles], [d for _, d in cycles]


def assess(state, freq, duty, vmin, vmax, c):
    u = c["hv_uncertainty_v"]
    if vmin - u <= 60 < vmax + u:
        return "BOUNDARY"
    if vmax + u <= 60:
        return "OK_OFF" if state == "OFF" else "REVIEW_BELOW"  # team baseline
    if state != "FLASH" or min(freq) < 2 - 1e-10 or max(freq) > 5 + 1e-10:
        return "FAIL_FLASH"
    band = c["duty_tolerance_pp"]
    if band == 0:
        return "REVIEW_DUTY"
    return "OK_TEAM_BAND" if all(abs(d-50) <= band for d in duty) else "FAIL_TEAM_DUTY"


class LampTransitions:
    def __init__(self):
        self.previous_target = None
        self.direction = 1
        self.anchor = None
        self.detected = {}

    def observe(self, target, low, high, state):
        direction = self.direction
        if self.previous_target is not None and target != self.previous_target:
            direction = 1 if target > self.previous_target else -1
        self.previous_target = target
        before, after, name = ("OFF", "FLASH", "Turn-on") if direction > 0 else ("FLASH", "OFF", "Turn-off")
        if direction != self.direction:
            self.direction = direction
            # Carry the peak into the descent only if it was confirmed flashing.
            if self.anchor is not None and self.anchor[0] != before:
                self.anchor = None
        event = None
        if state == after and name not in self.detected and self.anchor is not None and self.anchor[0] == before:
            _, previous_low, previous_high = self.anchor
            # A stepped sweep locates the switch between captures. Report both
            # the bracket and the measured HV at the first confirmed new state.
            lower = min(previous_low, low)
            upper = max(previous_high, high)
            measured = round((low + high) / 2, 2)
            event = (lower, upper, target, measured)
            self.detected[name] = event
        if state in ("OFF", "FLASH"):
            self.anchor = (state, low, high)
        elif name == "Turn-on":
            # A non-flashing peak cannot establish the descent's starting state.
            if self.anchor is not None and self.anchor[0] == "FLASH":
                self.anchor = None
        return (name, *event) if event is not None else None

    def summary(self, complete=False):
        parts = []
        for name in ("Turn-on", "Turn-off"):
            event = self.detected.get(name)
            if event is None:
                parts.append(f"{name} {'not detected' if complete else 'pending'}")
            else:
                lower, upper, _, measured = event
                parts.append(f"{name} {measured:.2f} V (range {lower:.2f}–{upper:.2f} V)")
        return " | ".join(parts)


def auto_sweep(c, query, write, scope, log, pool, check_only=False, transition_log=None):
    cmd = c["commands"]
    def error_check():
        reply = query(cmd["error"]).strip()
        if int(reply.split(",", 1)[0]) != 0:
            raise RuntimeError(f"Chroma error {reply}")

    def output_state():
        return query(cmd["output"]+"?").strip().upper()

    def sample():
        voltage = reading(query(cmd["read_voltage"]), "HV", -1, c["ovp_v"])
        current = reading(query(cmd["read_current"]), "current", -0.01, c["current_limit_a"])
        error_check()
        if current >= 0.98*c["current_limit_a"]:
            raise RuntimeError("Supply reached the configured current limit")
        return voltage

    if output_state() not in ("0", "OFF"):
        raise RuntimeError("Start with the Chroma output disabled")
    if abs(sample()) > c["settle_band_v"]:
        raise RuntimeError("Initial supply readback exceeds the zero-voltage band")
    statuses = []
    transitions = LampTransitions()
    transition_row = csv.writer(transition_log) if transition_log is not None else None
    if transition_row is not None:
        transition_row.writerow([
            "utc", "transition", "measured_lower_v", "measured_upper_v",
            "first_confirmed_target_v", "first_confirmed_measured_v",
        ])
        transition_log.flush()
    row = csv.writer(log)
    row.writerow(["utc","target_v","measured_min_v","measured_max_v","state","cycles",
                  "frequency_min_hz","frequency_max_hz","duty_min_pct","duty_max_pct","result"])
    abort_reason = ""
    interval = c.get("step_interval_s")
    improved_capture = interval is not None and not check_only
    span = 2 if improved_capture else (1 if interval else 10)
    if improved_capture:
        scope.write(f":TIM:RANG {span}")
        check_scope(scope, ":TIM:RANG")
    try:
        settings = () if check_only else (("voltage", 0), ("current", c["current_limit_a"]), ("ovp", c["ovp_v"]))
        for key, value in settings:
            write(f"{cmd[key]} {value}")
            error_check()
            actual = float(query(cmd[key]+"?"))
            if not math.isfinite(actual) or actual > value + 1e-10 or not math.isclose(actual, value, rel_tol=0.005, abs_tol=1e-10):
                raise RuntimeError(f"Chroma {key} setting readback {actual} differs from {value}")
        enabled = False
        for target in ([0] if check_only else c["points_v"]):
            step_start = time.monotonic()
            step_end = step_start + interval if interval else None
            capture_deadline = step_start + 10 if improved_capture else step_end
            if enabled and target == 0:
                write(cmd["output"]+" 0")
                enabled = False
            if not check_only:
                write(f"{cmd['voltage']} {target}")
            error_check()
            setting = float(query(cmd["voltage"]+"?"))
            if not check_only and not math.isclose(setting, target, abs_tol=0.01):
                raise RuntimeError("Voltage setting readback mismatch")
            if target and not enabled:
                write(cmd["output"]+" 1")
                enabled = True
            expected = ("1","ON") if enabled else ("0","OFF")
            if output_state() not in expected:
                raise RuntimeError("Unexpected Chroma output state")
            stable_since = None
            deadline = time.monotonic() + 30 + c["settle_seconds"]
            if step_end is not None:
                deadline = min(deadline, step_end)
            while time.monotonic() < deadline:
                measured = sample()
                if abs(measured-target) <= c["settle_band_v"]:
                    if stable_since is None:
                        stable_since = time.monotonic()
                    if time.monotonic()-stable_since >= c["settle_seconds"]:
                        break
                else:
                    stable_since = None
                time.sleep(0.02 if interval else 0.15)
            else:
                raise RuntimeError(f"Supply failed to settle at {target} V")
            capture_start = time.monotonic()
            def timing_error():
                elapsed = time.monotonic() - step_start
                return TimeoutError(f"Missed {capture_deadline-step_start:g} s deadline at {target:g} V: {capture_start-step_start:.2f} s setup/settling, {elapsed-(capture_start-step_start):.2f} s capture/readback")
            voltages = [measured]
            if improved_capture:
                # Keep checking Chroma readback during the lamp settling delay.
                ready_at = time.monotonic() + 0.5
                while time.monotonic() < ready_at:
                    voltage = sample()
                    if abs(voltage-target) > c["settle_band_v"]:
                        raise RuntimeError(f"HV left the {target} V band before capture")
                    voltages.append(voltage)
                    time.sleep(0.02)
            for attempt in range(1, 3 if improved_capture else 2):
                acquisition = pool.submit(get_trace, scope, c["channel"], span)
                deadline = time.monotonic() + 35
                while True:
                    voltage = sample()
                    if abs(voltage-target) > c["settle_band_v"]:
                        raise RuntimeError(f"HV left the {target} V band during capture")
                    voltages.append(voltage)
                    if acquisition.done():
                        break
                    if time.monotonic() > deadline:
                        raise TimeoutError("Scope capture timed out")
                    if capture_deadline is not None and time.monotonic() >= capture_deadline:
                        raise timing_error()
                    time.sleep(0.02 if interval else 0.15)
                samples, dt = acquisition.result()
                state, freq, duty = measure_trace(samples, dt, c)
                low, high = min(voltages), max(voltages)
                status = assess(state, freq, duty, low, high, c)
                if improved_capture:
                    print(f"{target:g} V capture {attempt}: {state}, "
                          f"CH{c['channel']} {min(samples):.3f} to {max(samples):.3f} V, "
                          f"{len(freq)} complete cycles", flush=True)
                if status != "FAIL_FLASH" or attempt == 2:
                    break
            stats = [min(freq), max(freq), min(duty), max(duty)] if freq else [""] * 4
            if capture_deadline is not None and time.monotonic() > capture_deadline:
                raise timing_error()
            row.writerow([datetime.now(timezone.utc).isoformat(),target,low,high,state,len(freq),*stats,status])
            log.flush()
            transition = transitions.observe(target, low, high, state)
            if transition is not None and transition_row is not None:
                transition_row.writerow([datetime.now(timezone.utc).isoformat(), *transition])
                transition_log.flush()
            summary = "" if check_only else f" | {transitions.summary()}"
            print(f"{target:g} V | {state} | {status}{summary}", flush=True)
            statuses.append(status)
            if step_end is not None:
                time.sleep(max(0, step_end - time.monotonic()))
        if check_only:
            if state != "OFF" or output_state() not in ("0", "OFF"):
                raise RuntimeError("Expected lamp and Chroma output OFF after timed bench check")
            print("Bench check complete. Timed 0 V measurement passed; output verified OFF.")
            return 0
    except BaseException as exc:
        abort_reason = f"Original failure: {exc}. "
        row.writerow([datetime.now(timezone.utc).isoformat(), "", "", "", "", "", "", "", "", "", f"ABORT: {exc}"])
        log.flush()
        raise
    finally:
        if not check_only:
            errors = []
            for command in (cmd["output"]+" 0", cmd["voltage"]+" 0"):
                try:
                    write(command)
                    error_check()
                except Exception as exc:
                    errors.append(str(exc))
            try:
                if output_state() not in ("0", "OFF"):
                    raise RuntimeError("output still enabled")
                deadline = time.monotonic() + 30
                while abs(reading(query(cmd["read_voltage"]), "shutdown readback", -1, 600)) > c["settle_band_v"]:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("supply readback did not return to zero band")
                    time.sleep(0.15)
            except Exception as exc:
                errors.append(str(exc))
            if errors:
                row.writerow([datetime.now(timezone.utc).isoformat(), "", "", "", "", "", "", "", "", "", f"SHUTDOWN ERROR: {errors}"])
                log.flush()
                raise RuntimeError(f"Could not confirm Chroma shutdown. Isolate the fixture. {abort_reason}{errors}")
    summary = transitions.summary(complete=True)
    failures = sum(status.startswith("FAIL") for status in statuses)
    if failures:
        print(f"Sweep complete. FAIL at {failures} of {len(statuses)} voltage points. See the results CSV. | {summary}")
        return 1
    if not any(s in ("REVIEW_DUTY", "OK_TEAM_BAND") for s in statuses):
        print(f"Sweep complete. REVIEW: no conclusive above-threshold capture. | {summary}")
        return 2
    if any(status.startswith("REVIEW") for status in statuses):
        print(f"Sweep complete. See the review items in the results CSV. | {summary}")
        return 2
    print(f"Sweep complete within the entered engineering criteria. | {summary}")
    return 0


def run_auto(path, check_only=False):
    with path.open("rb") as stream:
        c = tomllib.load(stream)
    validate_profile(c)
    import pyvisa
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    logfile = path.resolve().with_name(f"rml_2026_{stamp}.csv")
    with ExitStack() as stack:
        # Serialize double-clicks before either process can change an instrument.
        lockpath = Path(tempfile.gettempdir()) / "rml-62050e-600.lock"
        try:
            lock = lockpath.open("x")
        except FileExistsError:
            raise RuntimeError(f"Bench already locked: {lockpath}. After a crash, isolate and inspect the bench before clearing the lock.")
        lock.close()
        stack.callback(lockpath.unlink)
        manager = pyvisa.ResourceManager("@py")
        stack.callback(manager.close)
        if c["chroma_serial"]:
            raw_query, raw_write = serial_connection(stack, c["chroma_serial"], c["baud"])
        else:
            supply = visa_instrument(stack, manager, c["chroma_usb"], 5000)
            supply.query_delay = 0.05
            raw_query, raw_write = supply.query, supply.write

        def query(command):
            return instrument_call("Chroma query", raw_query, command)

        def write(command):
            return instrument_call("Chroma write", raw_write, command)

        print(identify(query, *CHROMA_MODELS))
        scope = ScopeConnection(visa_instrument(stack, manager, c["scope"], 30000))
        print(identify(scope.query, "DSOX1204G"))
        cmd = c["commands"]
        state = query(cmd["output"] + "?").strip().upper()
        if state not in ("0", "OFF"):
            raise RuntimeError(f"Chroma output must start OFF. Read back {state!r}")
        # Verify that each protection header supports readback before any setting write.
        for key in ("read_voltage", "read_current", "voltage", "current", "ovp"):
            header = cmd[key] if key.startswith("read_") else cmd[key] + "?"
            value = reading(query(header), header, -1, 1e6)
            print(f"Chroma {header} = {value:g}", flush=True)
            if key == "read_voltage" and abs(value) > c["settle_band_v"]:
                raise RuntimeError("Initial Chroma voltage exceeds the zero-voltage band")
        error = query(cmd["error"]).strip()
        if int(error.split(",", 1)[0]) != 0:
            raise RuntimeError(f"Chroma reported {error}")
        # Attribute an old acquisition error to the previous run. Preserve other faults.
        for _ in range(32):
            old_error = scope.query(":SYST:ERR?").strip()
            code = int(old_error.split(",", 1)[0])
            if code == 0:
                break
            if code not in (109, -420):
                raise RuntimeError(f"Scope reported before acquisition setup: {old_error}")
            print(f"Scope error queued before setup: {old_error}", flush=True)
        else:
            raise RuntimeError("Scope error queue did not clear before acquisition setup")
        ch = f"CHAN{c['channel']}"
        span = 1 if "step_interval_s" in c else 10
        for command in (":TIM:MODE MAIN", f":TIM:RANG {span}", ":TIM:POS 0", ":ACQ:TYPE NORM",
                        ":TRIG:SWE AUTO", f":{ch}:DISP ON", f":{ch}:COUP DC", f":{ch}:INV OFF"):
            scope.write(command)
            check_scope(scope, command)
        # Prove acquisition, scaling and the off-state before the first HV enable.
        samples, dt = get_trace(scope, c["channel"], span, configure=True)
        if measure_trace(samples, dt, c)[0] != "OFF":
            raise RuntimeError("Expected a stable lamp-off level during bench preflight")
        pool = stack.enter_context(ThreadPoolExecutor(max_workers=1))
        if check_only:
            import io
            return auto_sweep(c, query, None, scope, io.StringIO(), pool, check_only=True)
        log = stack.enter_context(logfile.open("x", newline=""))
        transition_path = logfile.with_name(f"{logfile.stem}_transitions.csv")
        transition_log = stack.enter_context(transition_path.open("x", newline=""))
        print(f"Transition CSV: {transition_path}", flush=True)
        print(f"Results: {logfile}", flush=True)
        return auto_sweep(c, query, write, scope, log, pool, transition_log=transition_log)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    chroma = parser.add_mutually_exclusive_group()
    chroma.add_argument("--chroma-usb", help="native USB VISA resource, USB...::INSTR")
    chroma.add_argument("--chroma-serial", help="serial adapter port, e.g. COM4 or /dev/cu.usbserial-...")
    parser.add_argument("--baud", type=int, help="configured baud rate for Chroma serial (8N1)")
    parser.add_argument("--scope", help="scope VISA resource (USB or LAN)")
    parser.add_argument("--scope-model", default="DSOX1204G", help="expected IDN model for a compatible Keysight scope")
    parser.add_argument("--visa-backend", default="@py", choices=("@py", "@ivi"))
    parser.add_argument("--channel", type=int, choices=range(1, 5))
    parser.add_argument("--active", choices=("low", "high"), help="signal level when the lamp is ON")
    parser.add_argument("--captures", type=int, default=1)
    parser.add_argument("--max-hv-drift", type=float, default=1.0, metavar="VOLTS",
                        help="maximum difference between supply readings before and after capture (default: 1 V)")
    parser.add_argument("--csv", type=Path, help="append measured values to this CSV file")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--identify", action="store_true", help="connect and query model identities only")
    mode.add_argument("--list", action="store_true", help="show available VISA and serial addresses")
    mode.add_argument("--init-auto", action="store_true", help="create bench profile and macOS launcher beside this script")
    mode.add_argument("--auto", type=Path, metavar="BENCH.toml", help="run the automated 2026 RML sweep")
    mode.add_argument("--check-bench", type=Path, metavar="BENCH.toml", help="check Chroma readbacks and scope acquisition with HV off")
    args = parser.parse_args()
    if args.init_auto:
        init_auto()
        return
    if args.auto or args.check_bench:
        def interrupt_run(signum, frame):
            raise KeyboardInterrupt(f"signal {signum}")
        signal.signal(signal.SIGTERM, interrupt_run)
        if hasattr(signal, "SIGHUP"):
            signal.signal(signal.SIGHUP, interrupt_run)
        return run_auto(args.auto or args.check_bench, check_only=bool(args.check_bench))

    if not args.list:
        if not args.scope or not (args.chroma_usb or args.chroma_serial):
            parser.error("specify --scope and either --chroma-usb or --chroma-serial")
        if args.chroma_usb:
            usb_address = args.chroma_usb.upper()
            if not usb_address.startswith("USB") or not usb_address.endswith("::INSTR"):
                parser.error("--chroma-usb requires a USB VISA INSTR resource")
            if usb_address == args.scope.upper():
                parser.error("scope and Chroma must use different addresses")
        if args.chroma_serial and (args.baud is None or args.baud <= 0):
            parser.error("--chroma-serial requires the configured positive --baud")
        if not args.identify and (args.channel is None or args.active is None):
            parser.error("measurements require --channel and --active")
        if args.captures < 1 or not math.isfinite(args.max_hv_drift) or args.max_hv_drift < 0:
            parser.error("use positive --captures and finite, nonnegative --max-hv-drift")

    import pyvisa

    with ExitStack() as stack:
        manager = pyvisa.ResourceManager(args.visa_backend)
        stack.callback(manager.close)
        if args.list:
            list_ports(manager)
            return

        if args.chroma_serial:
            chroma_query, _ = serial_connection(stack, args.chroma_serial, args.baud)
        else:
            chroma_query = visa_instrument(stack, manager, args.chroma_usb, 3000).query
        print(f"Chroma: {identify(chroma_query, *CHROMA_MODELS)}")
        scope = visa_instrument(stack, manager, args.scope, 30000)
        print(f"Scope:  {identify(scope.query, args.scope_model)}")
        if args.identify:
            return

        for command in (":TIM:MODE MAIN", ":TIM:RANG 10", ":TIM:POS 0", ":ACQ:TYPE NORM",
                        ":TRIG:SWE AUTO", f":CHAN{args.channel}:DISP ON"):
            scope.write(command)
        check_scope(scope)

        output = stack.enter_context(args.csv.open("a", newline="", encoding="utf-8")) if args.csv else None
        writer = None
        for _ in range(args.captures):
            result = capture(chroma_query, scope, args.channel, args.active, args.max_hv_drift)
            print(f"Chroma {result['chroma_v_before']:g} / {result['chroma_v_after']:g} V | "
                  f"{result['frequency_hz']:.4f} Hz | lamp ON {result['lamp_on_duty_pct']:.2f}%")
            if output is not None:
                if writer is None:
                    writer = csv.DictWriter(output, fieldnames=list(result))
                    if output.tell() == 0:
                        writer.writeheader()
                writer.writerow(result)
                output.flush()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        sys.exit(f"RML test error: {error}")
