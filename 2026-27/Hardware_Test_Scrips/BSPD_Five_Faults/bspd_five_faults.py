"""Functional checks for the four sensor window faults and the overlap timer."""

import time

from bspd_analysis import FAIL, PASS


WINDOW_CASES = (
    ("Current input low", "current", 0.0),
    ("Current input high", "current", 5.0),
    ("Brake input low", "brake", 0.0),
    ("Brake input high", "brake", 5.55),
)
OVERLAP = "Hard braking with high current"


def run_five_faults(b):
    def step(title, phase):
        b.ui.emit("fault_step", title=title, phase=phase)

    def sample_and_hold(seconds):
        # Keep the original measurement deadline, then hold the same state for viewing.
        def wait():
            b.sleep(seconds)
            if b.board is not None and b.ui.events:
                time.sleep(seconds)  # The GUI simulator normally advances a virtual clock.

        wait()
        voltage = b.out()
        wait()
        return voltage

    step("Power-up", "Establishing healthy inputs")
    b.power_on(ilim=b.s["ilim_first_a"])
    b.healthy()
    b.sleep(0.8)  # Allow power-on reset to release before checking the baseline.
    for number, (title, channel, stimulus) in enumerate(WINDOW_CASES, 1):
        active = f"{number}/5 · {title}"
        step(active, "Healthy baseline")
        before = b.out()
        step(active, "Applying fault")
        b.drive(**{channel: stimulus})
        fault = sample_and_hold(0.15)
        step(active, "Recovery")
        b.healthy()
        recovered = sample_and_hold(0.2)
        valid = before > b.out_state and fault < b.out_state and recovered > b.out_state
        b.record(title, fault, unit="V", verdict=PASS if valid else FAIL,
                 note=f"Command {stimulus:g} V; CH2 before/fault/recovered: "
                      f"{before:.2f} / {fault:.2f} / {recovered:.2f} V")

    active = f"5/5 · {OVERLAP}"

    # Isolate each valid asserted input before testing their timed overlap.
    alone = []
    for channel in ("brake", "current"):
        step(active, f"{channel.capitalize()} alone")
        b.healthy()
        b.drive(**{channel: b.A[channel]})
        alone.append(sample_and_hold(0.6))
    step(active, "Both inputs asserted")
    b.drive(brake=b.A["brake"])  # Current is already asserted.
    fault = sample_and_hold(1.0)
    step(active, "Recovery")
    b.healthy()
    recovered = sample_and_hold(0.2)
    valid = min(alone) > b.out_state and fault < b.out_state and recovered > b.out_state
    b.record(OVERLAP, fault, unit="V", verdict=PASS if valid else FAIL,
             note=f"CH2 with brake alone / current alone / both / recovered: "
                  f"{alone[0]:.2f} / {alone[1]:.2f} / {fault:.2f} / {recovered:.2f} V")
