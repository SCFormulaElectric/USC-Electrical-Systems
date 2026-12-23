"""SCPI drivers for the BSPD bench instruments.

Commands follow the Keysight programming guides for the EDU36311A, EDU33212A,
EDU34450A and InfiniiVision 1000 X (DSOX1204G). Confirm them against the
manuals for your firmware at first use: run --check-bench before any powered
suite. The simulated drivers in bspd_sim.py expose the same methods.
"""

import math
import time

PSU_MODELS = ("EDU36311A",)
GEN_MODELS = ("EDU33212A", "EDU33211A")
DMM_MODELS = ("EDU34450A",)
SCOPE_MODELS = ("DSOX1204G", "DSOX1204A", "EDUX1052G", "DSOX1202G")


class InstrumentError(RuntimeError):
    pass


class Visa:
    """Labelled wrapper so every SCPI failure names the instrument and command."""

    def __init__(self, label, inst):
        self.label, self.inst = label, inst

    def write(self, cmd):
        try:
            self.inst.write(cmd)
        except Exception as exc:
            raise InstrumentError(f"{self.label} write {cmd}: {exc}") from exc

    def query(self, cmd):
        try:
            return self.inst.query(cmd).strip()
        except Exception as exc:
            raise InstrumentError(f"{self.label} query {cmd}: {exc}") from exc

    def query_float(self, cmd, lo=-1e6, hi=1e6):
        reply = self.query(cmd)
        try:
            value = float(reply)
        except ValueError as exc:
            raise InstrumentError(f"{self.label} {cmd}: non-numeric reply {reply!r}") from exc
        if not math.isfinite(value) or not lo <= value <= hi:
            raise InstrumentError(f"{self.label} {cmd}: reply {reply!r} outside {lo:g}..{hi:g}")
        return value

    def query_binary(self, cmd):
        try:
            return self.inst.query_binary_values(cmd, datatype="B", container=bytes)
        except Exception as exc:
            raise InstrumentError(f"{self.label} binary query {cmd}: {exc}") from exc

    def check_errors(self, stage, err_cmd="SYST:ERR?"):
        for _ in range(16):
            reply = self.query(err_cmd)
            if int(reply.split(",", 1)[0]) == 0:
                return
            raise InstrumentError(f"{self.label} error after {stage}: {reply}")

    def identify(self, models):
        idn = self.query("*IDN?")
        fields = [f.strip().upper() for f in idn.split(",")]
        if len(fields) < 2 or fields[1] not in models:
            raise InstrumentError(f"{self.label}: expected {' or '.join(models)}, got {idn!r}")
        return idn


def open_visa(stack, manager, label, address, timeout_ms=10000):
    try:
        inst = manager.open_resource(address)
    except Exception as exc:
        raise InstrumentError(f"Open {label} at {address}: {exc}") from exc
    stack.callback(inst.close)
    inst.timeout = timeout_ms
    inst.read_termination = "\n"
    inst.write_termination = "\n"
    return Visa(label, inst)


class Psu:
    """EDU36311A. Only the VIN channel is driven; all channels are turned off at shutdown."""

    def __init__(self, visa, channel):
        self.v, self.ch = visa, channel

    def identify(self):
        return self.v.identify(PSU_MODELS)

    def set_voltage(self, volts):
        self.v.write(f"VOLT {volts:.4f},(@{self.ch})")

    def set_current_limit(self, amps):
        self.v.write(f"CURR {amps:.4f},(@{self.ch})")

    def set_ovp(self, volts):
        self.v.write(f"VOLT:PROT {volts:.3f},(@{self.ch})")

    def settings(self):
        q = self.v.query_float
        return {"voltage": q(f"VOLT? (@{self.ch})"), "current": q(f"CURR? (@{self.ch})"),
                "ovp": q(f"VOLT:PROT? (@{self.ch})")}

    def output(self, on):
        self.v.write(f"OUTP {'ON' if on else 'OFF'},(@{self.ch})")

    def is_on(self):
        return int(float(self.v.query(f"OUTP? (@{self.ch})"))) == 1

    def any_on(self):
        return any(int(float(x)) for x in self.v.query("OUTP? (@1:3)").split(","))

    def read_voltage(self):
        return self.v.query_float(f"MEAS:VOLT? (@{self.ch})", -1, 40)

    def read_current(self):
        return self.v.query_float(f"MEAS:CURR? (@{self.ch})", -0.1, 6)

    def all_off(self):
        self.v.write("OUTP OFF,(@1:3)")
        self.v.write(f"VOLT 0,(@{self.ch})")

    def check(self, stage):
        self.v.check_errors(stage)


class SensorSupply:
    """Two independent voltage sources on one EDU36311A VISA session."""
    def __init__(self, visa):
        self.channels = {ch: Psu(visa, ch) for ch in (1, 3)}
        self.idn = visa.identify(PSU_MODELS)
        if visa.query("OUTP:TRAC?") != "0":
            raise InstrumentError("Turn CH2/CH3 tracking OFF on the PSU before checking the bench.")

    def prepare(self, ch):
        channel = self.channels[ch]
        channel.output(False)
        if channel.is_on():
            raise InstrumentError(f"PSU CH{ch} did not switch off")
        channel.set_voltage(0.0)
        channel.set_current_limit(0.010)
        channel.set_ovp(6.0)
        channel.check(f"CH{ch} setup")
        settings = channel.settings()
        if abs(settings["ovp"] - 6.0) > 0.05 or abs(settings["current"] - 0.010) > 0.001:
            raise InstrumentError(f"PSU CH{ch} protection readback: {settings}")
        return settings["current"]

    def dc(self, ch, volts):
        channel = self.channels[ch]
        channel.set_voltage(volts)
        channel.check(f"CH{ch} set voltage")

    def output(self, ch, on):
        channel = self.channels[ch]
        channel.output(on)
        if channel.is_on() != on:
            raise InstrumentError(f"PSU CH{ch} output did not switch {'on' if on else 'off'}")

    def is_on(self, ch):
        return self.channels[ch].is_on()


class Gen:
    """EDU33212A. Output load is set to high impedance so the programmed value is the
    open-circuit voltage; the board's ~20 kOhm input loads the 50 Ohm source by ~0.25 %."""

    def __init__(self, visa):
        self.v = visa

    def identify(self):
        return self.v.identify(GEN_MODELS)

    def setup(self, ch, vmax, vmin=-0.5):
        self.v.write(f"OUTP{ch} OFF")
        self.v.write(f"OUTP{ch}:LOAD INF")
        self.v.write(f"SOUR{ch}:VOLT:LIM:HIGH {vmax:.3f}")
        self.v.write(f"SOUR{ch}:VOLT:LIM:LOW {vmin:.3f}")
        self.v.write(f"SOUR{ch}:VOLT:LIM:STAT ON")
        self.dc(ch, 0.0)
        self.check(f"generator CH{ch} setup")

    def _plain(self, ch):
        self.v.write(f"SOUR{ch}:BURS:STAT OFF")

    def dc(self, ch, volts):
        self._plain(ch)
        self.v.write(f"SOUR{ch}:FUNC DC")
        self.v.write(f"SOUR{ch}:VOLT:OFFS {volts:.4f}")

    def pulse(self, ch, low, high, width, period, ncycles=None):
        """Pulse train. ncycles=None runs continuously; otherwise one bus-triggered burst."""
        self._plain(ch)
        self.v.write(f"SOUR{ch}:FUNC PULS")
        self.v.write(f"SOUR{ch}:FUNC:PULS:PER {period:.6f}")
        self.v.write(f"SOUR{ch}:FUNC:PULS:WIDT {width:.6f}")
        self.v.write(f"SOUR{ch}:VOLT:HIGH {high:.4f}")
        self.v.write(f"SOUR{ch}:VOLT:LOW {low:.4f}")
        if ncycles:
            self.v.write(f"SOUR{ch}:BURS:MODE TRIG")
            self.v.write(f"SOUR{ch}:BURS:NCYC {int(ncycles)}")
            self.v.write(f"TRIG{ch}:SOUR BUS")
            self.v.write(f"SOUR{ch}:BURS:STAT ON")

    def sine(self, ch, offset, vpp, freq):
        self._plain(ch)
        self.v.write(f"SOUR{ch}:FUNC SIN")
        self.v.write(f"SOUR{ch}:FREQ {freq:.3f}")
        self.v.write(f"SOUR{ch}:VOLT {vpp:.4f}")
        self.v.write(f"SOUR{ch}:VOLT:OFFS {offset:.4f}")

    def output(self, ch, on):
        self.v.write(f"OUTP{ch} {'ON' if on else 'OFF'}")

    def is_on(self, ch):
        return int(float(self.v.query(f"OUTP{ch}?"))) == 1

    def trigger(self):
        self.v.write("*TRG")

    def limits(self, ch):
        q = self.v.query_float
        return {"high": q(f"SOUR{ch}:VOLT:LIM:HIGH?"), "low": q(f"SOUR{ch}:VOLT:LIM:LOW?"),
                "enabled": int(float(self.v.query(f"SOUR{ch}:VOLT:LIM:STAT?"))) == 1}

    def check(self, stage):
        self.v.check_errors(stage)


class Dmm:
    """EDU34450A: DC volts and two-wire resistance."""

    def __init__(self, visa):
        self.v = visa

    def identify(self):
        return self.v.identify(DMM_MODELS)

    def volts(self):
        return self.v.query_float("MEAS:VOLT:DC?", -1000, 1000)

    def ohms(self):
        """Returns float('inf') for an overload (open) reading."""
        reply = self.v.query("MEAS:RES?")
        value = float(reply)
        return math.inf if abs(value) > 1e30 else value

    def check(self, stage):
        self.v.check_errors(stage)


class Scope:
    """DSOX1204G. Probe attenuation is left as set on the scope."""

    def __init__(self, visa, points=10000):
        self.v, self.points = visa, points
        self.mode = None

    def identify(self):
        return self.v.identify(SCOPE_MODELS)

    def check(self, stage):
        self.v.check_errors(stage, ":SYST:ERR?")

    def clear_errors(self):
        for _ in range(32):
            if int(self.v.query(":SYST:ERR?").split(",", 1)[0]) == 0:
                return

    def setup_channel(self, ch, full_range, offset):
        for cmd in (f":CHAN{ch}:DISP ON", f":CHAN{ch}:COUP DC", f":CHAN{ch}:INV OFF",
                    f":CHAN{ch}:RANG {full_range:g}", f":CHAN{ch}:OFFS {offset:g}"):
            self.v.write(cmd)
        self.check(f"CH{ch} setup")

    def _level_mode(self):
        if self.mode != "level":
            for cmd in (":STOP", ":TIM:MODE MAIN", ":TIM:REF CENT", ":TIM:RANG 0.002",
                        ":TIM:POS 0", ":ACQ:TYPE NORM", ":TRIG:SWE AUTO"):
                self.v.write(cmd)
            self.mode = "level"

    def level(self, ch):
        """Average voltage of a short acquisition on one channel."""
        self._level_mode()
        self.v.write(f":DIG CHAN{ch}")
        if self.v.query("*OPC?") != "1":
            raise InstrumentError("Scope acquisition incomplete")
        return self.v.query_float(f":MEAS:VAV? CHAN{ch}", -100, 100)

    def arm(self, ch, level, slope, full_range, pre, peak=False):
        """Single acquisition, normal sweep, edge trigger. Trigger is t = 0, `pre` seconds
        from the left edge of the record."""
        self.mode = "single"
        for cmd in (":STOP", ":TIM:MODE MAIN", ":TIM:REF CENT", f":TIM:RANG {full_range:g}",
                    f":TIM:POS {full_range / 2 - pre:g}",
                    f":ACQ:TYPE {'PEAK' if peak else 'NORM'}", ":TRIG:MODE EDGE",
                    f":TRIG:EDGE:SOUR CHAN{ch}", f":TRIG:EDGE:LEV {level:g}",
                    f":TRIG:EDGE:SLOP {'POS' if slope == 'rise' else 'NEG'}", ":TRIG:SWE NORM"):
            self.v.write(cmd)
        self.v.query(":TER?")
        self.v.write(":SING")
        deadline = time.monotonic() + 5
        while int(float(self.v.query(":AER?"))) != 1:
            if time.monotonic() > deadline:
                raise InstrumentError("Scope did not arm")
            time.sleep(0.02)

    def triggered(self):
        return int(float(self.v.query(":TER?"))) == 1 or self._done()

    def _done(self):
        return not int(float(self.v.query(":OPER:COND?"))) & 8

    def wait(self, timeout, clock):
        """Wait for the single acquisition to finish. False on timeout (then stopped)."""
        deadline = clock.now() + timeout
        while not self._done():
            if clock.now() > deadline:
                self.v.write(":STOP")
                return False
            clock.sleep(0.05)
        return True

    def stop(self):
        self.v.write(":STOP")

    def fetch(self, channels):
        """Returns ({ch: [volts]}, dt, t0) where t0 is the first sample's time from trigger."""
        data, dt, t0 = {}, None, None
        for ch in channels:
            for cmd in (f":WAV:SOUR CHAN{ch}", ":WAV:FORM BYTE", ":WAV:UNS 1",
                        ":WAV:POIN:MODE RAW", f":WAV:POIN {self.points}"):
                self.v.write(cmd)
            pre = [float(x) for x in self.v.query(":WAV:PRE?").split(",")]
            raw = self.v.query_binary(":WAV:DATA?")
            if len(pre) != 10 or not raw:
                raise InstrumentError(f"Scope CH{ch}: invalid waveform preamble or no data")
            xinc, xorg, xref, yinc, yorg, yref = pre[4], pre[5], pre[6], pre[7], pre[8], pre[9]
            data[ch] = [(code - yref) * yinc + yorg for code in raw]
            dt, t0 = xinc, xorg - xref * xinc
        self.check("waveform transfer")
        return data, dt, t0
