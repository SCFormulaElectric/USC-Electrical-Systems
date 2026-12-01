# RML bench test · Formula SAE 2026

Use Python 3.11+ on the Mac. Extract this folder and open Terminal in it. Install the instrument dependencies once.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install pyvisa pyvisa-py pyusb libusb-package pyserial
.venv/bin/python rml_scope_test.py --list
```

Edit rml_bench.toml. Enter the actual Chroma USB VISA address or serial port and baud rate, scope channel, lamp-on polarity, approved HV current limit, fixture voltage rating, OVP trip and voltage uncertainty. Confirm the SCPI command profile against the supply manual and commission the fixture at low energy. The DSO address is prefilled for CN61307121. Supply a steady external 12 V, connect the representative lamp load, set scope probe attenuation and vertical range to capture the GLV waveform, and establish independent shutdown on loss of PC control. Operate an attended bench. A failed USB connection can leave the source energized. Verify discharge independently at the fixture before access.

Double-click **Run RML Test.command** on your Apple Silicon Mac. Click **Edit bench profile** to finish setup, then **Run** to energize the sweep. The window shows per-point voltage, frequency, duty cycle, cycle count, turn-on and turn-off voltage brackets, and the final bench verdict. **Stop** requests runner shutdown. For the command line, run `.venv/bin/python rml_scope_test.py --auto rml_bench.toml`. Each run writes a per-point CSV and a separate transitions CSV next to the profile. Exit 0 means the selected bench criteria were met, 2 means engineering review and 1 indicates a failed or aborted test. Inspect the last CSV row for any shutdown error. The supplied profile sweeps up to 404 V and returns to 0 V. Review points_v against the actual bench setup before running. Set OVP above the highest point and within the fixture rating.

## What gets scored

With GLV steady, the Chroma steps the simulated external tractive-system voltage. After the supply settles, the DSO captures the electrical lamp output. The test uses a hysteresis window to recognize both rails and measures complete periods and lamp-on widths at their midpoint. It logs the cycle count and worst-case frequency and duty limits at each point. Periods, incomplete flashing or stuck output above the threshold can fail the test. Inspect marginal timing readings alongside the scope timebase and probe uncertainty.

EV.5.10.4 and T.9.1.1 specify flashing at 2–5 Hz, 50% duty when the DC voltage exceeds 60 V. The low-side OFF checks and test voltages are team bench criteria. Readbacks spanning 60 V after the configured uncertainty are reported as BOUNDARY. Set duty_tolerance_pp to the team's chosen band in percentage points, or leave it zero for REVIEW_DUTY. The CSV assesses the single probed electrical output. Check actual illumination of both assemblies, lamp certifications, physical placement and hardwired control separately.

[2026 Formula SAE rules](https://www.formulaknightsracing.com/_files/ugd/742c10_60e00afcfde64f9cae59db562c356c9c.pdf) · [SAE RML FAQ 370](https://www.fsaeonline.com/cdsweb/rqa/ViewFAQ.aspx?faqnum=370)
