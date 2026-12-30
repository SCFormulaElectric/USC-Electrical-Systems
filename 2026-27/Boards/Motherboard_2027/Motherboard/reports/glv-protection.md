# SCFE27 motherboard GLV protection

[Earlier protection drawing](GLV-protection.pdf) · [Power distribution](../ECU_Sheets/Power_Managment.kicad_sch) · [Electronic fuses](../ECU_Sheets/Electronic_Fuses.kicad_sch) · [Connector map](ecu-connector-review.tsv)

## Fan supply

![F430, U403 and the three parallel fan supply capacitors](fan-supply.png)

F430 feeds the capacitors even when the fan is off. Place C425 (100 nF) and [C429](https://www.lcsc.com/product-detail/C28323.html) (1 µF, 50 V X7R) beside U403 VS, pin 15. Give both a short path into the power ground plane. U403 pin 1 returns through R429 and must carry no capacitor or motor return current.

Fit [C428](https://industrial.panasonic.com/sa/products/pt/aluminum-cap-lead/models/EEUFR1V471) (470 µF, 35 V, 105 °C) nearby with pad 1 positive on FAN_FUSED and the striped negative lead on GND. Allow for a nominal 10 mm diameter, 16 mm tall body on 5 mm pitch, tolerances, vent clearance and vibration support. Check assembled height before release.

Keep D423 and C427 close to the switched output with a short return to the fan power path. Use wide copper from J303.4 to J303.2 over continuous ground. Keep this current away from ADC and BSPD returns. See [motor-end wiring](J303.md#brushed-fan-harness).

**Bench checks.** Capture initial C428 charging at GLV power-up separately from fan startup and turn-off. Measure FAN_FUSED at U403, FAN_12V, logic rails and sensor ground with the actual harness under simultaneous cooling loads. Check fuse curves, voltage and ripple limits, MCU resets, CAN errors and false BSPD trips. Start with on/off operation. Verify D423 repetitive current, switching loss and temperatures before using supply PWM.

## Assembly schedule

Use nine Keystone 3568 MINI holders. Order the [Littelfuse 297 inserts](https://www.littelfuse.com/assetdocs/littelfuse_datasheet_297_mini32v.pdf?assetguid=42c9dd21-a88e-4328-8e67-2f832444faf1) separately. The schematic stores the holder under Manufacturer Part and the replaceable fuse under Fuse insert. The electronic parts retain the F401–F408 identifiers used by the indicator sheet.

| Position | Insert | Protected path |
|---|---|---|
| F400 | 15 A · 0297015.U | J303.1 through Q401 and R401 to LV_12V |
| F404 | 5 A · 0297005.U | MoTeC C125, J301.20 |
| F406 | 3 A · 0297003.U | Accumulator electronics, J301.42 |
| F407 | 3 A · 0297003.U | Roll hoop lights and buzzers, J301.51 |
| F409 | 2 A · 0297002.U | Shutdown contact chain, provisional for pulse tests |
| F410 | 2 A · 0297002.U | F401 only, independent of the auxiliary loads |
| F411 | 4 A · 0297004.U | F402, F403 and F405, about 2.31 A combined high-load estimate |
| F412 | 3 A · 0297003.U | F408 only, keeps inverter supply independent of DDAQ |
| F430 | 10 A · 0297010.U | Switched fan supply through U403 to J303.3, with fan return at J303.4 |

[J303 power connections](J303.md) include a separate pump feed from pin 5 to pin 6. Fuse that branch at its GLV distribution source. It bypasses F400 and R401.

A blown F411 removes brake 2, transceiver and DDAQ together. Brake 1 supplies the pressure sensor feeding the BSPD. F410 protects its feeder should F401 fail short. Verify the 2 A rating against the whole pressure-sensor lead, including its termination. Verify each F411 conductor and component against 4 A in case its electronic device fails short.

| Position | Device | ILIM resistance | Nominal limit | J301 |
|---|---|---|---:|---|
| F401 | TPS26601RHFR | R405 120 kΩ | 0.10 A | 1 |
| F402 | TPS26601RHFR | R406 120 kΩ | 0.10 A | 4 |
| F403 | TPS26601RHFR | R407 16 kΩ | 0.75 A | 18 |
| F405 | TPS26630RGER | R408 12 kΩ ∥ R410 18 kΩ = 7.2 kΩ | 2.50 A | 25 |
| F408 | TPS26630RGER | R409 16 kΩ ∥ R411 16 kΩ = 8 kΩ | 2.25 A | 58 and 59 |

Both resistors in each parallel pair must be populated. With resistance in kΩ, the nominal current in A is 12/R for the [TPS26601](https://www.ti.com/lit/ds/symlink/tps2660.pdf) and 18/R for the [TPS26630](https://www.ti.com/lit/ds/symlink/tps2663.pdf). Allow for device and resistor tolerances. These thresholds do not specify DC interrupt capacity.

## Operation and placement

- MODE is open. F401–F403 operate as electronic breakers. F405 and F408 limit current before latching off on persistent overload. SHDN uses its internal bias. Remove the fault before cycling GLV. Check brownout and power-cycle behavior. No VCU reset command is required.
- C405–C419 provide input and output bypass and slew control. D403–D407 clamp negative output excursions. Place each Schottky and bypass capacitor next to its device. Verify effective capacitance at voltage and temperature.
- Keep each TPS26601 RTN island and its exposed pad isolated from system GND. Connect each TPS26630 pad to GND. Review via treatment with the PCB fabricator. The TPS26630 channels omit the optional reverse-blocking FET. Test for backfeed from powered loads.
- D701–D708 indicate downstream voltage. They cannot distinguish a latched fault from missing input power. The transceiver and inverter supplies must tolerate the chosen ramp and the existing bus transients. KL30 and KL15 remain connected together. Review inverter wake sequencing separately.

## Before release

1. The [iso175](https://www.bender.de/fileadmin/content/Products/d/e/iso175_D00415_D_XXEN.pdf) needs its own recommended M 630 mA protection at the external positive supply tap. No dedicated IMD supply pin exists on J301. F406 also supplies the HVBP.
2. Confirm battery and feeder protection upstream of J303, J303 contact rating, and the separate fan and pump feeds. Calculate the prospective short current. The 297 is rated 1 kA at 32 V DC and must exceed the local theoretical short current. Check all reduced conductors, fuse coordination and the small LV_12V taps under [2027 V1 EV.7.6](../../../../FSAE_Rules_2027_V1.pdf).
3. With HV isolated, check brake sensor voltage, trip response to loss of each sensor, eFuse startup, simultaneous lamp check, load currents, thermal rise and safe recovery. Confirm the BSPD responds independently to loss of brake 1 supply.
4. F409 requires pulse and switch validation. The [GV24 B coil](https://www.sensata.com/sites/default/files/a/sensata-gigavac-gv24-sereies-800v-contactors-datasheet.pdf) can draw 3.9 A for 75 ms at nominal conditions. Check actual sequencing, low and high battery, cold pickup, repeated hot starts and DC interruption through every SDC contact. Resolve the separate HVBP precharge relay discrepancy before applying HV.

After the J303 update, KiCad 10.0.6 reported zero ERC errors and the same 131 warnings. All exported parts have assigned footprints. Validate actual fuse and conductor performance before release.
