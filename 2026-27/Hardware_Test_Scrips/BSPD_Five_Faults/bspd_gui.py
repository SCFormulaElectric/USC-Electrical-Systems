#!/usr/bin/env python3
"""BSPD 2027 bench GUI (tkinter; macOS and Linux).

Runs bspd_bench.py as a subprocess and shows its JSON event stream. Keeping
the engine in its own process means a GUI crash cannot leave the bench
energised mid-test: the engine's own shutdown path always runs. Stop sends
SIGINT, which makes the engine switch every output off before exiting.
"""

import json
import os
import queue
import signal
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bspd_bench import DEFAULT_SUITES, SUITES  # noqa: E402

PROFILE = HERE / "bspd_bench.toml"
COLOURS = {"PASS": "#1e7d32", "FAIL": "#c62828", "REVIEW": "#ef6c00", "SKIP": "#6d4c41", "INFO": "#455a64"}


def open_path(path):
    if sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    elif os.name == "nt":
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(path)])


class App:
    def __init__(self, root, simulate=False, five_faults=False):
        self.five_faults = five_faults
        self.root = root
        self.proc = None
        self.events = queue.Queue()
        self.outdir = None
        self.stopping = False
        self.shutdown_error = False
        root.title("BSPD five fault test" if five_faults else "BSPD 2027 bench test · Formula SAE")
        root.geometry("1100x720")
        root.minsize(900, 560)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        top = ttk.Frame(root, padding=(14, 10))
        top.pack(fill="x")
        self.status = tk.Label(top, text="READY", font=("TkDefaultFont", 28, "bold"), anchor="w")
        self.status.pack(side="left")
        self.detail = ttk.Label(top, text=f"Profile: {PROFILE.name}", anchor="e")
        self.detail.pack(side="right")

        if five_faults:
            live = ttk.LabelFrame(root, text="Live fault test", padding=(12, 5))
            live.pack(fill="x", padx=14, pady=(0, 8))
            self.active_fault = tk.StringVar(value="Idle")
            ttk.Label(live, textvariable=self.active_fault, font=("TkDefaultFont", 13, "bold")).pack(anchor="w")
            settings = ttk.Frame(live)
            settings.pack(anchor="w")
            self.sensor_values = {}
            for name, channel in (("brake", 1), ("current", 3)):
                self.sensor_values[name] = tk.StringVar(value="—")
                ttk.Label(settings, text=f"{name.capitalize()} CH{channel} setpoint").pack(side="left")
                ttk.Label(settings, textvariable=self.sensor_values[name], width=12).pack(side="left", padx=(5, 15))

        body = ttk.Frame(root, padding=(14, 0))
        body.pack(fill="both", expand=True)
        left = ttk.LabelFrame(body, text="Fault modes" if five_faults else "Suites", padding=8)
        left.pack(side="left", fill="y")
        self.suite_vars = {}
        if five_faults:
            from bspd_five_faults import OVERLAP, WINDOW_CASES
            ttk.Label(left, text="PSU CH1 → brake (J1-4)\nPSU CH3 → current (J1-3)\nPSU CH2 → VIN (J1-6)").pack(anchor="w")
            ttk.Label(left, text="Scope CH2 → J1-2 (BSPD_FAULT)").pack(anchor="w", pady=(0, 8))
            for title in [case[0] for case in WINDOW_CASES] + [OVERLAP]:
                ttk.Label(left, text=title).pack(anchor="w", pady=2)
        else:
            for name, title, _ in SUITES:
                var = tk.BooleanVar(value=name in DEFAULT_SUITES and name != "preflight")
                self.suite_vars[name] = var
                state = "disabled" if name == "preflight" else "normal"
                cb = ttk.Checkbutton(left, text=title, variable=var, state=state)
                cb.pack(anchor="w")
            ttk.Label(left, text="(preflight always runs first)", foreground="#666").pack(anchor="w", pady=(2, 8))
            soak = ttk.Frame(left)
            soak.pack(anchor="w")
            ttk.Label(soak, text="Soak minutes").pack(side="left")
            self.soak = tk.StringVar(value="120")
            ttk.Entry(soak, textvariable=self.soak, width=6).pack(side="left", padx=4)
        self.simulate = tk.BooleanVar(value=simulate)
        ttk.Checkbutton(left, text="Simulate (no hardware)", variable=self.simulate).pack(anchor="w", pady=(10, 0))
        if not five_faults:
            row = ttk.Frame(left)
            row.pack(anchor="w", pady=(4, 0))
            ttk.Button(row, text="All", command=lambda: self.select(True)).pack(side="left")
            ttk.Button(row, text="None", command=lambda: self.select(False)).pack(side="left", padx=4)

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        buttons = ttk.Frame(right)
        buttons.pack(fill="x", pady=(0, 6))
        self.b_check = ttk.Button(buttons, text="Check bench (outputs off)", command=lambda: self.launch(True))
        self.b_run = ttk.Button(buttons, text="Run five faults" if five_faults else "Run", command=lambda: self.launch(False))
        self.b_stop = ttk.Button(buttons, text="Stop", command=self.stop, state="disabled")
        self.b_edit = ttk.Button(buttons, text="Edit profile", command=lambda: open_path(PROFILE))
        self.b_results = ttk.Button(buttons, text="Open results", command=self.open_results, state="disabled")
        for b in (self.b_check, self.b_run, self.b_stop, self.b_edit, self.b_results):
            b.pack(side="left", padx=(0, 6))

        cols = ("suite", "test", "measured", "limits", "verdict", "note")
        self.tree = ttk.Treeview(right, columns=cols, show="headings", height=16)
        widths = {"suite": 120, "test": 300, "measured": 110, "limits": 150, "verdict": 70, "note": 260}
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=widths[c], anchor="w", stretch=c in ("test", "note"))
        for verdict, colour in COLOURS.items():
            self.tree.tag_configure(verdict, foreground=colour)
        scroll = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        table = ttk.Frame(right)
        table.pack(fill="both", expand=True)
        self.tree.pack(in_=table, side="left", fill="both", expand=True)
        scroll.pack(in_=table, side="left", fill="y")

        self.counts = ttk.Label(right, text="")
        self.counts.pack(anchor="w", pady=(4, 0))
        self.log = tk.Text(right, height=8, wrap="word", font=("TkFixedFont", 10))
        self.log.pack(fill="x", pady=(6, 10))
        self.log.configure(state="disabled")
        self.tally = {}
        root.after(100, self.poll)

    # ------------------------------------------------------------------
    def select(self, value):
        for name, var in self.suite_vars.items():
            if name not in ("preflight", "soak"):
                var.set(value)

    def write_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_status(self, text, colour="black"):
        self.status.configure(text=text, fg=colour)

    def running(self, on):
        self.b_run.configure(state="disabled" if on else "normal")
        self.b_check.configure(state="disabled" if on else "normal")
        self.b_stop.configure(state="normal" if on else "disabled")

    def launch(self, check_only):
        if self.proc:
            return
        cmd = [sys.executable, "-u", str(HERE / "bspd_bench.py"), "--events"]
        if self.five_faults:
            cmd.append("--five-faults")
        if check_only:
            cmd += ["--check-bench", str(PROFILE)]
        elif self.five_faults:
            cmd += ["--run", str(PROFILE)]
        else:
            suites = [n for n, v in self.suite_vars.items() if v.get() and n not in ("preflight", "soak")]
            cmd += ["--run", str(PROFILE)]
            if suites:
                cmd += ["--suite", ",".join(suites)]
            if self.suite_vars["soak"].get():
                try:
                    minutes = float(self.soak.get())
                except ValueError:
                    messagebox.showerror("Soak", "Enter the soak length in minutes")
                    return
                cmd += ["--soak", f"{minutes:g}"]
                if not suites:
                    cmd += ["--suite", "soak"]
        if self.simulate.get():
            cmd.append("--simulate")
        elif not check_only and not messagebox.askokcancel(
                "Energise bench?",
                "This drives VIN and the sensor inputs on the real bench.\n\nCurrent-limited 12 V supply, "
                "harness connected, 10 kΩ load on J1-2, attended bench?", icon="warning"):
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.tally = {}
        self.counts.configure(text="")
        self.outdir, self.stopping, self.shutdown_error = None, False, False
        if self.five_faults:
            self.active_fault.set("Connecting")
            for value in self.sensor_values.values():
                value.set("—")
            self.shutdown_confirmed = False
        self.write_log("$ " + " ".join(cmd[2:]))
        self.proc = subprocess.Popen(cmd, cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, bufsize=1)
        threading.Thread(target=self.reader, args=(self.proc,), daemon=True).start()
        self.running(True)
        self.set_status("RUNNING")
        self.detail.configure(text="Starting…")

    def reader(self, proc):
        for line in proc.stdout:
            self.events.put(line)
        proc.wait()
        self.events.put(None)

    def poll(self):
        try:
            while True:
                line = self.events.get_nowait()
                if line is None:
                    self.finished()
                    continue
                self.handle(line)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def handle(self, line):
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            self.write_log(line)
            return
        kind = ev.get("event")
        if kind == "log":
            self.write_log(ev["text"])
        elif kind == "start":
            self.outdir = Path(ev["outdir"])
            self.b_results.configure(state="normal")
        elif kind == "fault_step":
            self.active_fault.set(f"{ev['title']}  ·  {ev['phase']}")
        elif kind == "sensor_setting":
            volts = ev["volts"]
            self.sensor_values[ev["sensor"]].set("Off" if volts is None else f"{volts:.2f} V")
        elif kind == "shutdown_state":
            self.shutdown_confirmed = ev["confirmed"]
        elif kind == "suite":
            if self.five_faults and ev["name"] == "preflight":
                self.active_fault.set("Checking bench")
            self.detail.configure(text=ev["title"])
            self.write_log(f"=== {ev['title']} ===")
        elif kind == "row":
            lim = ""
            if ev["lo"] or ev["hi"]:
                lim = f"{ev['lo'] or '−∞'} … {ev['hi'] or '∞'} {ev['unit']}"
            item = self.tree.insert("", "end", values=(ev["suite"], ev["test"], f"{ev['measured']} {ev['unit']}",
                                                       lim, ev["verdict"], ev["note"]), tags=(ev["verdict"],))
            self.tree.see(item)
            if ev["verdict"] == "FAIL":
                detail = " ".join(filter(None, (str(ev["measured"]), ev["unit"], ev["note"])))
                self.write_log(f"FAIL {ev['test']} — {detail}")
            self.tally[ev["verdict"]] = self.tally.get(ev["verdict"], 0) + 1
            self.counts.configure(text="   ".join(f"{k} {v}" for k, v in sorted(self.tally.items())))
            if ev["test"] == "SHUTDOWN ERROR":
                self.shutdown_error = True
        elif kind == "prompt":
            self.prompt(ev["text"], ev.get("kind", "continue"))
        elif kind == "done":
            self.done_event = ev

    def prompt(self, text, kind):
        win = tk.Toplevel(self.root)
        win.title("Operator step")
        win.transient(self.root)
        win.resizable(False, False)
        ttk.Label(win, text=text, wraplength=460, justify="left", padding=16).pack()
        row = ttk.Frame(win, padding=(16, 0, 16, 14))
        row.pack(fill="x")
        answered = {"value": "abort"}

        def answer(value):
            answered["value"] = value
            win.destroy()

        choices = [("Pass", "pass"), ("Fail", "fail")] if kind == "passfail" else [("Continue", "continue")]
        choices += [("Skip", "skip"), ("Abort run", "abort")]
        for label, value in choices:
            ttk.Button(row, text=label, command=lambda v=value: answer(v)).pack(side="left", padx=(0, 6))
        win.protocol("WM_DELETE_WINDOW", lambda: answer("abort"))
        win.grab_set()
        win.lift()
        self.root.wait_window(win)
        self.send(answered["value"])

    def send(self, text):
        if self.proc and self.proc.stdin:
            try:
                self.proc.stdin.write(text + "\n")
                self.proc.stdin.flush()
            except (BrokenPipeError, OSError):
                pass

    def finished(self):
        proc, self.proc = self.proc, None
        code = proc.returncode if proc else 1
        self.running(False)
        if self.shutdown_error:
            label, colour = "SHUTDOWN ERROR", COLOURS["FAIL"]
        elif self.stopping:
            label, colour = "STOPPED", COLOURS["FAIL"]
        else:
            label, colour = {0: ("PASS", COLOURS["PASS"]), 2: ("REVIEW", COLOURS["REVIEW"])}.get(
                code, ("FAIL", COLOURS["FAIL"]))
        if self.five_faults:
            self.active_fault.set("Idle")
            for value in self.sensor_values.values():
                value.set("Off" if self.shutdown_confirmed else "Unconfirmed")
        self.set_status(label, colour)
        self.detail.configure(text=f"Exit {code}" + (f" · {self.outdir}" if self.outdir else ""))
        self.write_log(f"Engine exited with code {code}")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.stopping = True
            self.set_status("STOPPING…", COLOURS["REVIEW"])
            self.b_stop.configure(state="disabled")
            self.proc.send_signal(signal.SIGINT)

    def open_results(self):
        if self.outdir:
            report = self.outdir / "report.md"
            open_path(report if report.exists() else self.outdir)

    def on_close(self):
        if self.proc and self.proc.poll() is None:
            if not messagebox.askyesno("Test running", "Stop the run and switch all outputs off?"):
                return
            self.stop()
            self.root.after(500, self.on_close)
            return
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("clam" if sys.platform.startswith("linux") else ttk.Style(root).theme_use())
    except tk.TclError:
        pass
    App(root, simulate="--simulate" in sys.argv, five_faults="--five-faults" in sys.argv)
    root.mainloop()


if __name__ == "__main__":
    main()
