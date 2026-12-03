"""Pure analysis helpers for the BSPD bench. No instrument I/O, so every
function here can be unit tested on synthetic data."""

import math
import statistics

PASS, FAIL, REVIEW, INFO, SKIP = "PASS", "FAIL", "REVIEW", "INFO", "SKIP"


def verdict(measured, lo=None, hi=None, soft=False):
    """PASS inside [lo, hi]; FAIL (or REVIEW when soft) outside; INFO without limits."""
    if lo is None and hi is None:
        return INFO
    if measured is None or not isinstance(measured, (int, float)) or math.isnan(measured):
        return REVIEW if soft else FAIL
    ok = (lo is None or measured >= lo) and (hi is None or measured <= hi)
    if ok:
        return PASS
    return REVIEW if soft else FAIL


def exit_code(verdicts):
    """0 all pass, 1 any FAIL, 2 any REVIEW or SKIP."""
    verdicts = list(verdicts)
    if any(v == FAIL for v in verdicts):
        return 1
    if any(v in (REVIEW, SKIP) for v in verdicts):
        return 2
    return 0


def crossings(samples, dt, t0, level, slope="any"):
    """Interpolated times where samples cross level. slope: rise, fall or any."""
    times = []
    for i in range(1, len(samples)):
        a, b = samples[i - 1], samples[i]
        rising = a < level <= b
        falling = a > level >= b
        if (rising and slope in ("rise", "any")) or (falling and slope in ("fall", "any")):
            frac = (level - a) / (b - a)
            times.append(t0 + (i - 1 + frac) * dt)
    return times


def first_after(times, t):
    return next((x for x in times if x >= t), None)


def edge_delay(out, dt, t0, out_level, slope="fall", after=0.0):
    """Time of the first output edge at or after `after` (trigger is t = 0)."""
    return first_after(crossings(out, dt, t0, out_level, slope), after)


def rise_fall_time(samples, dt, t0, low, high, slope):
    """10-90 % transition time of the first edge in the record."""
    span = high - low
    l10, l90 = low + 0.1 * span, low + 0.9 * span
    if slope == "rise":
        a = first_after(crossings(samples, dt, t0, l10, "rise"), t0)
        b = first_after(crossings(samples, dt, t0, l90, "rise"), a if a is not None else t0)
    else:
        a = first_after(crossings(samples, dt, t0, l90, "fall"), t0)
        b = first_after(crossings(samples, dt, t0, l10, "fall"), a if a is not None else t0)
    if a is None or b is None:
        return None
    return max(b - a, dt)


def high_while_below(vin, out, vin_limit, out_level):
    """Count samples where the output is HIGH although VIN is below vin_limit.
    Returns (count, lowest VIN seen while the output was HIGH)."""
    count, lowest = 0, None
    for v, o in zip(vin, out):
        if o > out_level and v < vin_limit:
            count += 1
            lowest = v if lowest is None else min(lowest, v)
    return count, lowest


def high_duration(out, dt, out_level):
    return sum(dt for v in out if v > out_level)


def low_coverage(cond, out, out_level):
    """Fraction of samples where cond is true that also have the output LOW."""
    n = hits = 0
    for c, o in zip(cond, out):
        if c:
            n += 1
            hits += o <= out_level
    return (hits / n) if n else None


def bisect_edge(probe, lo, hi, resolution, max_iter=20):
    """probe(x) -> bool. Requires probe(lo) != probe(hi). Narrows to resolution.
    Returns (x_false_side, x_true_side) using the orientation of probe(hi)."""
    hi_state = probe(hi)
    lo_state = probe(lo)
    if hi_state == lo_state:
        return None
    for _ in range(max_iter):
        if abs(hi - lo) <= resolution:
            break
        mid = (lo + hi) / 2
        if probe(mid) == hi_state:
            hi = mid
        else:
            lo = mid
    return lo, hi


def frange(start, stop, step):
    """Inclusive float range in either direction."""
    step = abs(step) if stop >= start else -abs(step)
    n = int(math.floor((stop - start) / step + 1e-9))
    return [round(start + i * step, 6) for i in range(n + 1)]


def scaled(limits, ref, ref_nominal=5.0):
    """Scale [nominal, lo, hi] by the measured reference."""
    s = (ref / ref_nominal) if ref else 1.0
    return [x * s for x in limits]


def stats(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
    }
