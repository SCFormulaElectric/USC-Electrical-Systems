"""End-to-end runs of the engine against the simulated board."""

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def run(*extra):
    out = Path(tempfile.mkdtemp(prefix="bspd_sim_")) / "run"
    proc = subprocess.run([sys.executable, str(HERE / "bspd_bench.py"), "--run", str(HERE / "bspd_bench.toml"),
                           "--simulate", "--yes", "--out", str(out), *extra],
                          capture_output=True, text=True, timeout=300)
    with (out / "results.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    return proc.returncode, rows, out


def verdict(rows, test_prefix):
    return [r["verdict"] for r in rows if r["test"].startswith(test_prefix)]


class HealthyBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.rows, cls.out = run()

    def test_passes(self):
        bad = [(r["suite"], r["test"], r["verdict"]) for r in self.rows if r["verdict"] not in ("PASS", "INFO")]
        self.assertEqual(bad, [])
        self.assertEqual(self.code, 0)

    def test_every_default_suite_ran(self):
        sys.path.insert(0, str(HERE))
        from bspd_bench import DEFAULT_SUITES
        self.assertEqual(set(DEFAULT_SUITES) - {"post_checks"} - {r["suite"] for r in self.rows}, set())

    def test_timer_measured_near_270_ms(self):
        row = next(r for r in self.rows if r["test"].startswith("1 s overlap, current first"))
        self.assertAlmostEqual(float(row["measured"]), 270, delta=3)

    def test_report_and_traces_written(self):
        self.assertTrue((self.out / "report.md").read_text().startswith("# BSPD 2027 bench report: PASS"))
        self.assertTrue((self.out / "scope_timer_1s_overlap.csv").exists())


class InjectedFaults(unittest.TestCase):
    def test_slow_timer_fails_timer_window(self):
        code, rows, _ = run("--sim-fault", "slow_timer", "--suite", "timer")
        self.assertEqual(code, 1)
        self.assertEqual(verdict(rows, "1 s overlap, current first"), ["FAIL"])
        self.assertEqual(verdict(rows, "1 s overlap: within EV.8.7.2"), ["PASS"])

    def test_missing_uv_detected(self):
        code, rows, _ = run("--sim-fault", "no_uv", "--suite", "supply_failsafe")
        self.assertEqual(code, 1)
        self.assertIn("FAIL", verdict(rows, "Fail-safe ramp"))
        self.assertEqual(verdict(rows, "VIN 10.5 V"), ["FAIL"])

    def test_stuck_brake_comparator_detected(self):
        code, rows, _ = run("--sim-fault", "stuck_brake", "--suite", "single_threshold_hold")
        self.assertEqual(code, 1)
        self.assertEqual(verdict(rows, "current threshold alone"), ["FAIL"])


class Safety(unittest.TestCase):
    def test_yes_refused_without_simulate(self):
        proc = subprocess.run([sys.executable, str(HERE / "bspd_bench.py"), "--run", "x.toml", "--yes"],
                              capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("--yes is only allowed with --simulate", proc.stderr)

    def test_inputs_refused_without_vin(self):
        sys.path.insert(0, str(HERE))
        import bspd_bench as bb
        from bspd_sim import SimBoard, SimDmm, SimGen, SimPsu, SimScope, VirtualClock

        cfg = bb.tomllib.loads(bb.DEFAULT_PROFILE)
        board = SimBoard()
        with tempfile.TemporaryDirectory() as tmp:
            ui = bb.UI(yes=True)
            rec = bb.Recorder(Path(tmp), ui)
            b = bb.Bench(cfg, ui, rec, SimPsu(board), SimGen(board), SimDmm(board), SimScope(board),
                         VirtualClock(board), Path(tmp), board)
            with self.assertRaises(bb.SafetyError):
                b.healthy()
            b.power_on()
            b.healthy()
            with self.assertRaises(bb.SafetyError):
                b.set_vin(4.0)
            with self.assertRaises(bb.SafetyError):
                b.set_vin(17.0)
            rec.close()

    def test_profile_rejects_6v_channel_for_vin(self):
        sys.path.insert(0, str(HERE))
        import bspd_bench as bb

        cfg = bb.tomllib.loads(bb.DEFAULT_PROFILE)
        cfg["instruments"]["vin_channel"] = 1
        with self.assertRaises(ValueError):
            bb.validate(cfg, simulate=True)


if __name__ == "__main__":
    unittest.main()
