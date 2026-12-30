#!/usr/bin/env python3
"""Check the motherboard KiCad XML netlist and exercise ideal pickup logic.

Usage: python3 reset_guard_test.py motherboard.xml
Assumes ideal edges at the Schmitt output, a detected fault at MR, and the
specified power-on reset. Mechanical dropout, bounce, ramps, timing races,
power transistor faults and analog transients need separate fixture tests.
"""
import itertools
import sys
from xml.etree import ElementTree as ET


def check_netlist(filename):
    xml = ET.parse(filename)
    parts = {c.get('ref'): c for c in xml.findall('components/comp')}
    nets = {p.get('ref') + '.' + p.get('pin'): n.get('name')
            for n in xml.findall('nets/net') for p in n}
    def pins(*items):
        actual = {nets[p] for p in items}
        assert len(actual) == 1, (items, actual)
        return next(iter(actual))

    # Check the actual two pickup switches and the four independent hold paths.
    supply = pins('Q103.2', 'R126.2', 'K104.2', 'K105.2', 'K106.2', 'K107.2')
    intermediate = pins('Q103.3', 'Q112.2', 'R154.1')
    bus = pins('Q112.3', 'D102.2', 'D104.2', 'D105.2', 'D111.2', 'TP108.1')
    assert len({supply, intermediate, bus}) == 3
    pins('Q112.1', 'R154.2', 'R153.2')
    pins('Q113.3', 'R153.1')
    pins('R151.2', 'Q113.1', 'R152.1')
    pins('R122.2', 'Q104.1', 'R127.2')
    pins('Q104.3', 'R125.1')
    pins('Q103.1', 'R125.2', 'R126.1')
    holds = set()
    channels = [('K106', 'Q101', 'D102'), ('K105', 'Q109', 'D104'),
                ('K104', 'Q110', 'D105'), ('K107', 'Q111', 'D111')]
    for j, (relay, sink, diode) in enumerate(channels):
        holds.add(pins(relay+'.3', relay+'.6', diode+'.1'))
        pins(relay+'.1', sink+'.3')
        upper = 'R'+str(133 + 2*j)
        lower = 'R'+str(134 + 2*j)
        pins(sink+'.1', upper+'.1')
        pins(upper+'.2', lower+'.1', 'U101.'+str(5+2*j))
        pins(lower+'.2', 'U101.12')
        assert parts[upper].findtext('value') == '220k'
        assert parts[lower].findtext('value') == '22k'
    assert len(holds) == 4 and holds.isdisjoint({supply, intermediate, bus})
    pins('U101.4', 'U101.6', 'U101.8', 'U101.10', 'R141.2', 'R142.1')
    pins('U101.1', 'U101.2', 'U101.13', 'U101.14', 'U103.3', 'R144.2', 'TP101.1')
    pins('U103.4', 'R145.2')
    pins('U103.1', 'R146.2', 'U105.1', 'TP102.1')
    pins('J102.1', 'R143.1', 'R132.1', 'R131.2')
    pins('U201.39', 'R132.2', 'C101.1')
    pins('R143.2', 'C102.1', 'U102.2')
    pins('U102.4', 'U104.1', 'U105.3', 'TP103.1')
    pins('U104.4', 'R149.2', 'R150.1')
    pins('U104.3', 'R148.1')
    pins('U105.5', 'U106.1')
    window = pins('U104.6', 'U106.2', 'TP104.1')
    gate = pins('U106.4', 'U105.13', 'R151.1', 'TP105.1')
    request = pins('U201.38', 'U105.11', 'R147.1', 'TP106.1')
    pickup = pins('U105.9', 'R122.1', 'TP107.1')
    high = pins('U101.3', 'U102.5', 'U103.5', 'U103.6', 'U104.5',
                'U105.2', 'U105.4', 'U105.10', 'U105.12', 'U105.14', 'U106.5',
                'R141.1', 'R144.1', 'R145.1', 'R146.1', 'R149.1')
    low = pins('U101.12', 'U102.3', 'U103.2', 'U104.2', 'U105.7', 'U106.3',
               'R142.2', 'R147.2', 'R148.2', 'R150.2', 'R152.2', 'TP109.1',
               'Q104.2', 'Q113.2', 'J102.2')
    assert (high, low) == ('/+3.3V', 'GND')
    assert len({window, gate, request, pickup, high, low}) == 6
    values = {'U104':'LTC6993IS6-1', 'U105':'SN74HCS74DR', 'U106':'SN74LVC1G08DBVR',
              'U103':'TPS3808G33DBVR', 'R145':'100k', 'R148':'121k', 'R149':'1M',
              'R150':'523k', 'R141':'82k', 'R142':'10k'}
    for ref, value in values.items():
        assert parts[ref].findtext('value') == value, ref
    return 32768 * 121 / 50 / 1000  # LTC6993-1 DIVCODE 5, milliseconds


class Pickup:
    """Event model of the supervisor, non-retriggerable timer and U105."""
    def __init__(self, width, recovery):
        self.width, self.recovery = width, recovery
        self.ready_at, self.end = recovery, 0
        self.pressed = self.pe7 = self.armed = self.pickup = False

    def step(self, t, pressed, pe7, permits=0b1111, power=True):
        if not power or permits != 0b1111:
            self.ready_at = t + self.recovery
        if t < self.ready_at:
            self.armed = False
        if t >= self.end:
            self.pickup = False
        if pressed and not self.pressed:
            if t >= self.end:
                self.end = t + self.width
            if t >= self.ready_at:
                self.armed = True
        self.gate = self.armed and t < self.end
        if not self.gate:
            self.pickup = False
        elif pe7 and not self.pe7:
            self.pickup = True
        self.pressed, self.pe7 = pressed, pe7
        return self.gate and self.pickup


def exercise(width):
    count = 0
    # Screen independent 1% RSET, 100 ppm/K over 65 K and 3% timer error.
    for sign, recovery in itertools.product((-1, 1), (180, 420)):
        duration = width*(1+sign*.01)*(1+sign*.0065)*(1+sign*.03)
        def new():
            return Pickup(duration, recovery)

        p = new()
        assert not p.step(0, True, True)
        assert not p.step(500, True, True)  # held through power-up
        assert not p.step(600, False, True)
        assert not p.step(700, True, True)  # PE7 already high
        assert not p.step(900, True, True)
        p = new()
        assert not p.step(500, True, False)
        assert not p.step(600, True, True)  # late request
        p = new()
        assert not p.step(500, True, False)
        assert p.step(520, True, True)
        assert p.step(530, False, False)
        assert p.step(540, True, True)  # repeated edge cannot extend the window
        assert not p.step(500+duration+.01, True, True)
        assert not p.gate and not p.pickup
        assert not p.step(700, True, False)
        assert not p.step(710, True, True)
        for cause in range(5):  # one of four gate losses or logic supply loss
            mask = 15 ^ (1 << cause) if cause < 4 else 15
            for offset in range(-10, 101):
                p = new()
                for dt in range(-10, 105):
                    tripped = dt == offset
                    out = p.step(500+dt, dt >= 0, dt >= 20,
                                 mask if tripped else 15, not (tripped and cause == 4))
                    assert out == (20 <= dt < min(duration, offset))
                    if dt >= offset:
                        assert not p.gate and not p.pickup
                assert not p.step(1200, True, True)
                assert not p.step(1210, True, False)
                assert not p.step(1230, True, True)
                assert not p.step(1300, False, False)
                assert not p.step(1400, True, False)
                assert p.step(1420, True, True)
                count += 1
    print(f'PASS: netlist, held and repeated requests, {count} fault sequences. '
          f'Nominal window {width:.3f} ms.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable assertions')
    exercise(check_netlist(sys.argv[1]))
