"""Behavioural model of the BSPD 2027 R2 board and simulated bench instruments.

The model follows BSPD_2027_test_plan.md: inputs halved by 10k/10k dividers,
LM2901 window comparators with the documented thresholds and hysteresis, a
39 kOhm x 10 uF timer that trips at REF_HALF, VP undervoltage at ~11.1 V VIN,
an MCP809 power-on reset and a wired-OR permit driving the output. Time is
virtual: VirtualClock.sleep advances the model instantly, so a full run takes
seconds. It exists to exercise the engine and GUI without hardware; it does
not replace measurements on a real board.
"""

import bisect
import math

LOAD = 20000 / (20000 + 50)          # 50 Ohm generator into ~20 kOhm input
CALL_S = 0.002                       # simulated SCPI latency
HISTORY_S = 120.0

FAULTS = {
    "slow_timer": "R27 too large: timer ~420 ms",
    "no_uv": "VP undervoltage comparator missing",
    "stuck_brake": "Hard_Brake comparator stuck active",
}


class SimBoard:
    def __init__(self, faults=()):
        unknown = set(faults) - set(FAULTS)
        if unknown:
            raise ValueError(f"Unknown simulated fault(s): {', '.join(sorted(unknown))}")
        self.faults = set(faults)
        self.tau = 0.39 * (1.55 if "slow_timer" in self.faults else 1.0)
        self.tau_discharge = 0.0005
        self.t = 0.0
        self.psu_set, self.psu_on = 0.0, False
        self.gen = {1: GenChannel(), 2: GenChannel()}
        self.gen_map = {"current": 1, "brake": 2}
        self.timer = 0.0
        self.hc = self.hb = False
        self.por = False
        self.por_release = None
        self.hist = []
        self.times = []
        self.scope2 = "vin"
        self.dmm_net = "TP4"
        self._record()

    # ---- electrical model -------------------------------------------------
    def vin(self):
        return self.psu_set if self.psu_on else 0.0

    def rails(self):
        vin = self.vin()
        vp = max(0.0, vin - 0.35)
        v5 = 5.0 if vp > 6.7 else max(0.0, vp - 1.7)
        ref = 5.0 if vp > 5.6 else max(0.0, vp * 0.85)
        return vin, vp, v5, ref

    def raw(self, name, t=None):
        g = self.gen[self.gen_map[name]]
        value = g.value(self.t if t is None else t)
        return 0.0 if value is None else value * LOAD

    def _evaluate(self):
        vin, vp, v5, ref = self.rails()
        s = ref / 5.0
        ni = min(self.raw("current") / 2, v5 + 0.3)
        nb = min(self.raw("brake") / 2, v5 + 0.3)
        if ni > 1.3175 * s:
            self.hc = True
        elif ni < 1.311 * s:
            self.hc = False
        if nb > 1.003 * s:
            self.hb = True
        elif nb < 0.969 * s:
            self.hb = False
        if "stuck_brake" in self.faults:
            self.hb = True
        powered = vp > 3.0
        faults = {
            "i_low": ni < 0.0495 * s, "i_high": ni > 2.44 * s,
            "b_low": nb < 0.400 * s, "b_high": nb > 2.68 * s,
            "uv": vp < 10.75 and "no_uv" not in self.faults,
            "timer": self.timer > ref / 2,
        }
        if v5 < 4.5:
            self.por, self.por_release = False, None
        elif not self.por:
            if self.por_release is None:
                self.por_release = self.t + 0.2
            if self.t >= self.por_release - 1e-12:
                self.por = True
        permit = powered and self.por and not any(faults.values())
        out = 9.0 * vp / 11.65 if permit else 0.02
        draw = 0.0 if vp < 0.5 else 0.015 * min(1.0, vp / 11.65) + (0.0 if permit else 0.0015)
        self.state = {"out": out, "vin": vin, "vp": vp, "5v": v5, "5v_ref": ref,
                      "current": self.raw("current"), "brake": self.raw("brake"),
                      "timer": self.timer, "por": v5 if self.por else 0.02,
                      "draw": draw, "charging": powered and self.hc and self.hb}
        return self.state

    def _record(self):
        st = self._evaluate()
        self.hist.append((self.t, st["out"], st["vin"], st["current"], st["brake"],
                          st["timer"], st["por"]))
        self.times.append(self.t)
        if self.times[0] < self.t - 1.5 * HISTORY_S:
            cut = bisect.bisect_left(self.times, self.t - HISTORY_S)
            del self.hist[:cut], self.times[:cut]

    def _next_break(self, t_end):
        nb = min(t_end, self.t + 0.005)
        for g in self.gen.values():
            nb = min(nb, g.next_break(self.t))
        if self.por_release is not None and not self.por and self.por_release > self.t:
            nb = min(nb, self.por_release)
        return max(nb, self.t + 1e-7)

    def advance(self, t_end):
        while self.t < t_end - 1e-10:
            st = self._evaluate()
            nb = self._next_break(t_end)
            dt = nb - self.t
            v, v5 = self.timer, st["5v"]
            trip = st["5v_ref"] / 2
            if st["charging"]:
                if v < trip < v5:
                    tc = self.tau * math.log((v5 - v) / (v5 - trip))
                    if tc < dt:
                        dt = tc + 1e-7
                self.timer = v5 - (v5 - v) * math.exp(-dt / self.tau)
            else:
                if v > trip > 0:
                    td = self.tau_discharge * math.log(v / trip)
                    if td < dt:
                        dt = td + 1e-7
                self.timer = v * math.exp(-dt / self.tau_discharge)
            self.t += dt
            self._record()

    def touch(self):
        """Instrument changed something: record the new state at the current time."""
        self._record()

    # ---- probes -----------------------------------------------------------
    def net(self, name):
        st = self._evaluate()
        s = st["5v_ref"] / 5.0
        powered = st["vp"] > 3.0
        nodes = {
            "TP1": 0.0495 * s, "TP2": 2.440 * s, "TP3": 1.316 * s,
            "TP5": 0.400 * s, "TP6": 2.680 * s, "TP7": 0.996 * s,
            "REF_HALF": 2.5 * s,
        }
        if name in nodes:
            return nodes[name] if powered else 0.0
        return {
            "TP4": st["current"], "TP8": st["brake"], "5V": st["5v"], "5V_REF": st["5v_ref"],
            "VP": st["vp"], "BSPD_FAULT": st["out"], "TIMER": st["timer"], "POR_N": st["por"],
        }[name]

    def apply_probe(self, hint):
        if not hint:
            return
        if "scope2" in hint:
            self.scope2 = hint["scope2"]
        if "dmm" in hint:
            self.dmm_net = hint["dmm"]

    def signal_index(self, ch):
        name = {1: "out", 2: self.scope2, 3: "brake", 4: "current"}[ch]
        return {"out": 1, "vin": 2, "current": 3, "brake": 4, "timer": 5, "por": 6}[name]


class GenChannel:
    def __init__(self):
        self.on = False
        self.func = "DC"
        self.offset = 0.0
        self.low = self.high = 0.0
        self.width = self.period = 1.0
        self.ncycles = None
        self.start = None      # time the waveform (or triggered burst) began
        self.vpp = 0.0
        self.freq = 1.0

    def value(self, t):
        if not self.on:
            return None
        if self.func == "DC":
            return self.offset
        if self.func == "SIN":
            return self.offset + self.vpp / 2 * math.sin(2 * math.pi * self.freq * (t - (self.start or 0)))
        if self.start is None or t < self.start:
            return self.low
        k = math.floor((t - self.start) / self.period + 1e-12)
        if self.ncycles and k >= self.ncycles:
            return self.low
        phase = (t - self.start) - k * self.period
        return self.high if phase < self.width - 1e-12 else self.low

    def next_break(self, t):
        if not self.on or self.func == "DC":
            return math.inf
        if self.func == "SIN":
            return t + 1 / (self.freq * 20)
        if self.start is None:
            return math.inf
        if t < self.start:
            return self.start
        k = math.floor((t - self.start) / self.period + 1e-12)
        if self.ncycles and k >= self.ncycles:
            return math.inf
        base = self.start + k * self.period
        edge = base + self.width
        return edge if edge > t + 1e-12 else base + self.period


class VirtualClock:
    def __init__(self, board):
        self.board = board

    def now(self):
        return self.board.t

    def sleep(self, seconds):
        if seconds > 0:
            self.board.advance(self.board.t + seconds)


def _tick(board, seconds=CALL_S):
    board.advance(board.t + seconds)


class SimPsu:
    def __init__(self, board):
        self.b = board
        self.ilim, self.ovp = 0.0, 0.0
        self.on = {1: False, 2: False, 3: False}

    def identify(self):
        return "Keysight Technologies,EDU36311A,SIM0001,sim"

    def set_voltage(self, volts):
        _tick(self.b)
        self.b.psu_set = volts
        self.b.touch()

    def set_current_limit(self, amps):
        self.ilim = amps

    def set_ovp(self, volts):
        self.ovp = volts

    def settings(self):
        return {"voltage": self.b.psu_set, "current": self.ilim, "ovp": self.ovp}

    def output(self, on):
        _tick(self.b)
        self.b.psu_on = on
        self.b.touch()

    def is_on(self):
        return self.b.psu_on

    def any_on(self):
        return self.b.psu_on

    def read_voltage(self):
        _tick(self.b)
        return self.b.vin()

    def read_current(self):
        _tick(self.b)
        return self.b.state["draw"]

    def all_off(self):
        self.output(False)
        self.set_voltage(0.0)

    def check(self, stage):
        pass


class SimGen:
    def __init__(self, board):
        self.b = board
        self.lim = {1: 10.0, 2: 10.0}

    def identify(self):
        return "Keysight Technologies,EDU33212A,SIM0002,sim"

    def setup(self, ch, vmax, vmin=-0.5):
        self.lim[ch] = vmax
        self.output(ch, False)
        self.dc(ch, 0.0)

    def _ch(self, ch):
        _tick(self.b)
        return self.b.gen[ch]

    def _clip(self, ch, v):
        if v > self.lim[ch] + 1e-9:
            raise RuntimeError(f"Simulated generator CH{ch}: {v} V exceeds the {self.lim[ch]} V limit")
        return v

    def dc(self, ch, volts):
        g = self._ch(ch)
        g.func, g.offset, g.ncycles = "DC", self._clip(ch, volts), None
        self.b.touch()

    def pulse(self, ch, low, high, width, period, ncycles=None):
        g = self._ch(ch)
        g.func, g.low, g.high = "PULS", low, self._clip(ch, high)
        g.width, g.period, g.ncycles = width, period, ncycles
        g.start = None if ncycles else self.b.t
        self.b.touch()

    def sine(self, ch, offset, vpp, freq):
        g = self._ch(ch)
        self._clip(ch, offset + vpp / 2)
        g.func, g.offset, g.vpp, g.freq, g.start, g.ncycles = "SIN", offset, vpp, freq, self.b.t, None
        self.b.touch()

    def output(self, ch, on):
        g = self._ch(ch)
        g.on = on
        if on and g.func != "DC" and not g.ncycles:
            g.start = self.b.t
        self.b.touch()

    def is_on(self, ch):
        return self.b.gen[ch].on

    def trigger(self):
        _tick(self.b)
        for g in self.b.gen.values():
            if g.on and g.func == "PULS" and g.ncycles:
                g.start = self.b.t
        self.b.touch()

    def limits(self, ch):
        return {"high": self.lim[ch], "low": -0.5, "enabled": True}

    def check(self, stage):
        pass


class SimSensorSupply(SimGen):
    """Model the two DC sensor outputs independently of the board supply."""
    def __init__(self, board):
        super().__init__(board)
        board.gen = {1: GenChannel(), 3: GenChannel()}
        board.gen_map = {"brake": 1, "current": 3}

    def prepare(self, ch):
        self.setup(ch, 5.55)
        return 0.010


class SimDmm:
    def __init__(self, board):
        self.b = board

    def identify(self):
        return "Keysight Technologies,EDU34450A,SIM0003,sim"

    def volts(self):
        _tick(self.b, 0.05)
        return self.b.net(self.b.dmm_net)

    def ohms(self):
        _tick(self.b, 0.1)
        return {"VIN": math.inf, "5V": 1000.0, "CURRENT_RAW": 20000.0, "BRAKE_RAW": 20000.0,
                "BSPD_FAULT": 47000.0, "VP-5V_REF": 3300.0}.get(self.b.dmm_net, math.inf)

    def check(self, stage):
        pass


class SimScope:
    def __init__(self, board, points=4000):
        self.b, self.points = board, points
        self.armed = None

    def identify(self):
        return "KEYSIGHT TECHNOLOGIES,DSOX1204G,SIM0004,sim"

    def check(self, stage):
        pass

    def clear_errors(self):
        pass

    def setup_channel(self, ch, full_range, offset):
        pass

    def level(self, ch):
        _tick(self.b, 0.02)
        st = self.b.hist[-1]
        return st[self.b.signal_index(ch)]

    def arm(self, ch, level, slope, full_range, pre, peak=False):
        _tick(self.b, 0.05)
        self.armed = {"idx": self.b.signal_index(ch), "level": level, "slope": slope,
                      "range": full_range, "pre": pre, "t": self.b.t, "trig": None}

    def _find_trigger(self):
        a = self.armed
        if a["trig"] is not None:
            return a["trig"]
        hist, lv, k = self.b.hist, a["level"], a["idx"]
        start = max(1, bisect.bisect_left(self.b.times, a.get("scanned", a["t"])))
        for i in range(start, len(hist)):
            x, y = hist[i - 1][k], hist[i][k]
            if (a["slope"] == "rise" and x < lv <= y) or (a["slope"] == "fall" and x > lv >= y):
                a["trig"] = hist[i][0]
                return a["trig"]
        a["scanned"] = hist[-1][0]
        return None

    def triggered(self):
        return self.armed is not None and self._find_trigger() is not None

    def wait(self, timeout, clock):
        a = self.armed
        deadline = self.b.t + timeout
        while True:
            trig = self._find_trigger()
            if trig is not None:
                end = trig - a["pre"] + a["range"]
                if self.b.t < end:
                    self.b.advance(end)
                return True
            if self.b.t >= deadline:
                return False
            self.b.advance(min(deadline, self.b.t + 0.02))

    def stop(self):
        pass

    def fetch(self, channels):
        a = self.armed
        trig = self._find_trigger()
        _tick(self.b, 0.05 * len(channels))
        if trig is None:
            raise RuntimeError("Simulated scope: no trigger to fetch")
        times = self.b.times
        dt = a["range"] / self.points
        t0 = -a["pre"]
        data = {ch: [] for ch in channels}
        idx = {ch: self.b.signal_index(ch) for ch in channels}
        for i in range(self.points):
            t = trig + t0 + i * dt
            j = max(0, bisect.bisect_right(times, t) - 1)
            row = self.b.hist[j]
            for ch in channels:
                data[ch].append(row[idx[ch]])
        return data, dt, t0
