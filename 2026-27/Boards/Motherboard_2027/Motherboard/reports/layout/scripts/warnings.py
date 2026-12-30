"""Regenerate warnings.csv from completed KiCad reports. No changes to CAD files."""
# This file is intentionally named warnings.py. Preserve Python's standard
# module if another script in this directory uses "import warnings".
if __name__ == 'warnings':
    import os as _os
    _stdlib_warnings = _os.path.join(_os.path.dirname(_os.__file__), 'warnings.py')
    with open(_stdlib_warnings, 'rb') as _source:
        exec(compile(_source.read(), _stdlib_warnings, 'exec'))
else:
    import csv
    import json
    import math
    import re
    from collections import Counter
    from pathlib import Path

    L = Path(__file__).resolve().parents[1]

    def records(name):
        return json.loads((L / name).read_text())

    def table(name):
        with (L / name).open(newline='') as stream:
            return list(csv.DictReader(stream))

    def erc_items(doc):
        return Counter((s['path'], json.dumps(v, sort_keys=True))
                       for s in doc['sheets'] for v in s['violations'])

    d, e = records('reopened-drc.json'), records('erc.json')
    for section in ('violations', 'schematic_parity', 'unconnected_items', 'ignored_checks'):
        assert d[section] == records('drc.json')[section], section
    assert not d['unconnected_items'] and not d['ignored_checks']
    assert erc_items(e) == erc_items(records('baseline/erc.json'))
    assert e['ignored_checks'] == records('baseline/erc.json')['ignored_checks']
    parts = {r['ref']: r for r in table('parts.csv')}
    env = {r['ref']: r for r in table('envelopes.csv')}
    pads = {(r['ref'], r['pad']): r for r in table('pads.csv') if r['pad']}

    # Symmetric local model extents in X,Y including leads, measured in mm.
    # The three 0805 parts use F.Fab. All offsets in plane are zero. D425
    # has an additional -90 degree model rotation. Full Z fit is out of scope.
    def nominal_box(ref):
        p = parts[ref]
        if p['library'] == 'Capacitor_SMD:C_0805_2012Metric':
            w, h = 1.0, 0.625
        else:
            model = Path(p['models'].replace('${KIPRJMOD}', str(L.parents[1])))
            points = re.findall(r'point\s*\[(.*?)\]', model.read_text(), re.S)
            coords = [tuple(float(a)*2.54 for a in xyz.split())
                      for group in points for xyz in group.split(',') if xyz.strip()]
            w, h = (max(abs(v[i]) for v in coords) for i in range(2))
        if round(float(p['angle'])/90 - (ref == 'D425')) % 2:
            w, h = h, w
        x, y = float(p['x_mm']), float(p['y_mm'])
        return x-w, y-h, x+w, y+h

    def nominal_gap(a, b):
        l, t, r, k = nominal_box(a)
        u, v, z, w = nominal_box(b)
        return math.hypot(max(0, l-z, u-r), max(0, t-w, v-k))

    def disposition(v):
        t = v['type']
        obj = v['items'][0]['description']
        r = obj.split()[1]
        if t == 'missing_courtyard':
            a = env[r]
            b = a['nearest']
            g = float(a['box_gap_mm'])
            text = f'Nearest footprint box {b}, {g:+.4f} mm.'
            if g < 0.10:
                gap = nominal_gap(r, b)
                assert gap > 0, r
                text += f' Nominal parts with leads clear by {gap:.4f} mm in projection.'
            return text + ' Confirm tolerances, nozzle and rework space with assembler.'
        if t == 'lib_footprint_mismatch':
            assert r in ('J207', 'J302', 'J304')
            return 'Keep clipped front silk at board edge. Pads match import. Recheck ink if reloading library.'
        if t == 'footprint_filters_mismatch':
            if r.startswith('D'):
                assert parts[r]['value'] == '1N4148WS'
                assert [pads[r, i]['function'][0] for i in '12'] == ['K','A']
                return 'Keep assigned SOD-323 for 1N4148WS, K1 and A2. Check reel and cathode orientation.'
            if r.startswith('H'):
                assert pads[r,'1']['net'] == 'GND'
                return 'Keep grounded mounting pad. Verify washer and enclosure bond.'
            if r.startswith('TP'):
                return f"Keep one probe pad on {pads[r,'1']['net']}. Check physical probe access."
            if r == 'F201':
                return 'Keep two-terminal 0451003_MRL fuse. Verify 3 A fast part on BOM.'
            assert r == 'J102'
            return 'Keep 2x01 reset connector, 1 RESET_SW_N and 2 GND. Confirm keyed harness.'
        if t == 'endpoint_off_grid':
            return 'Inherited endpoint. Exported connectivity unchanged. Recheck joins before grid edits.'
        if t == 'lib_symbol_mismatch':
            if r.startswith('#PWR'):
                return 'Retain embedded GND symbol. Verify ground connectivity on any library refresh.'
            assert [pads[r, i]['function'][0] for i in '123'] == ['G','S','D']
            return 'Retain embedded AO3400A, G1 S2 D3 in exported pads. Compare before library update.'
        assert t == 'pin_to_pin'
        if r == 'U202':
            assert pads['U202','2']['net'] == 'GND'
            return 'SDX tied to GND with a power flag. Confirm permitted strap and disabled auxiliary interface.'
        nets = {pads[tuple(q['description'].split()[1:4:2])]['net'] for q in v['items']}
        assert r.startswith('K') and len(nets) == 1
        return f'Unspecified relay pin type on {nets.pop()}. Preserve net. Verify physical pinout and shutdown states.'

    rows = []

    def append(group, sheet, v):
        assert v['severity'] == 'warning'
        items = v['items']
        rows.append([len(rows)+1, group, sheet, v['severity'], v['type'], v['description'],
                     ' | '.join(i['description'] for i in items),
                     ' | '.join(i['uuid'] for i in items),
                     ' | '.join(f"{i['pos']['x']},{i['pos']['y']}" for i in items),
                     disposition(v)])

    for v in d['violations']:
        append('DRC', '', v)
    for v in d['schematic_parity']:
        assert v['type'] == 'footprint_filters_mismatch'
        append('Parity', '', v)
    for sheet in e['sheets']:
        for v in sheet['violations']:
            append('ERC', sheet['path'], v)
    print(Counter(row[1] for row in rows))
    with (L / 'warnings.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['id','source','sheet','severity','type','description','items','uuids','reported_xy_mm','disposition'])
        writer.writerows(rows)
