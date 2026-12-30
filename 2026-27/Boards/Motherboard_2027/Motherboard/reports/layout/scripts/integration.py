"""Compare verified layout CSV and KiCad XML to the routed parent in Git.
Run from Motherboard after verify.sh. Pass the repository root if using a scratch copy.
"""
from pathlib import Path
import csv, hashlib, io, json, subprocess, sys
import xml.etree.ElementTree as ET

base = "07202b7ab6b4b59d9ec0be234592d11846ae4138"
prefix = "2026-27/Boards/Motherboard_2027/Motherboard/reports/layout/"
layout = Path("reports/layout")
repo = sys.argv[1] if len(sys.argv) > 1 else "."
review = Path("../Motherboard_review")

def prior(name):
    return subprocess.check_output(["git", "-C", repo, "show", base + ":" + prefix + name])

def ledger(name, key):
    def rows(data):
        records = list(csv.DictReader(io.StringIO(data.decode())))
        keyed = {r[key]: r for r in records}
        assert len(keyed) == len(records)
        return keyed
    return rows(prior(name)), rows((layout / name).read_bytes())

def pins(data):
    root = ET.fromstring(data)
    return {(p.get("ref"), p.get("pin")): n.get("name")
            for n in root.findall("nets/net") for p in n}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for path in [Path("Motherboard.kicad_pcb"), Path("Motherboard.kicad_sch"),
             Path("Motherboard.kicad_dru"), *Path("ECU_Sheets").glob("*.kicad_sch")]:
    assert digest(path) == digest(review / path), path
before = json.loads(prior("verification.json"))
after = json.loads((layout / "verification.json").read_text())
assert after["board_sha256"] == digest(Path("Motherboard.kicad_pcb"))
assert before["rules_sha256"] == after["rules_sha256"]
assert before["layers"] == after["layers"] == 4
assert before["zones"] == after["zones"] == 36
old, new = pins(prior("final.xml")), pins((layout / "final.xml").read_bytes())
expected = {("U201", "43"): "/VCU/BSPD_BRAKE", ("U201", "45"): "/VCU/BSPD_CURRENT"}
for ref, names in {
    "J208": ["GND", "/+3.3V", "/VCU/+5V", "/VCU/V7"],
    "R282": ["Hard_Brake", "Net-(R282-Pad2)"],
    "R283": ["Net-(R282-Pad2)", "/VCU/BSPD_BRAKE"],
    "R284": ["/VCU/BSPD_BRAKE", "GND"],
    "R285": ["High_Current", "Net-(R285-Pad2)"],
    "R286": ["Net-(R285-Pad2)", "/VCU/BSPD_CURRENT"],
    "R287": ["/VCU/BSPD_CURRENT", "GND"]
}.items():
    expected.update({(ref, str(i)): name for i, name in enumerate(names, 1)})
assert new == {**old, **expected}
assert new["U201", "44"] == new["R274", "1"] == "/BUZZER_EN"
assert old["U201", "43"].startswith("unconnected-") and old["U201", "45"].startswith("unconnected-")
parts, updated = ledger("parts.csv", "ref")
for r, row in parts.items():
    assert updated[r] == row, r
pads, current = ledger("pads.csv", "uuid")
for uid, row in pads.items():
    key = row["ref"], row["pad"]
    if key in expected:
        row.update(net=expected[key], type="bidirectional")
    assert current[uid] == row, key
copper, final = ledger("copper.csv", "uuid")
# The upstream minimum changed the land of one existing USB supply via.
usb = "b598a6ce-dfde-4cdd-80da-949210c7295b"
assert copper[usb]["net"] == "/USB_VBUS" and copper[usb]["layer"] == "via"
assert copper[usb]["width_mm"] == "0.55" and copper[usb]["drill_mm"] == "0.3"
for uid, row in copper.items():
    expected_row = dict(row, width_mm="0.6") if uid == usb else row
    assert final[uid] == expected_row, uid
for project in [Path("Motherboard.kicad_pro"), review / "Motherboard.kicad_pro"]:
    assert json.loads(project.read_text())["board"]["design_settings"]["rules"]["min_via_diameter"] == 0.6
added = [final[uid] for uid in final.keys() - copper.keys()]
assert all(t["net"] in expected.values() and t["layer"] in ("F.Cu", "B.Cu", "via") for t in added)
counts = {l: sum(t["layer"] == l for t in added) for l in ("F.Cu", "B.Cu", "via")}
result = dict(parent=base, board_sha256=after["board_sha256"], copies_match=True,
              original_placements_retained=len(parts), original_pads_retained=len(pads),
              added_parts=sorted(updated.keys() - parts.keys()), original_copper_retained=len(copper),
              resized_via=dict(uuid=usb, old_mm=0.55, new_mm=0.60, drill_mm=0.30),
              added_copper=counts, added_trace_mm=round(sum(float(t["length_mm"]) for t in added), 3),
              changed_existing_pins={r + "." + p: new[r, p] for r, p in old if new[r, p] != old[r, p]})
(layout / "integration.json").write_text(json.dumps(result, indent=2) + "\n")
print(result)
