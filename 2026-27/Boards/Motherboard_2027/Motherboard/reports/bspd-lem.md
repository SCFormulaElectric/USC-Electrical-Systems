# External LEM on J304

[Motherboard](motherboard-interconnect.png) · [BSPD](bspd.png) · [VCU](vcu.png) · [Harness pinout](ecu-connector-review.tsv)

The motherboard uses an external [LEM DHAB S/134](https://www.lem.com/sites/default/files/products_datasheets/dhab_s_134.pdf). The BSPD operates on CH1 in hardware. CH2 is for VCU telemetry only. The outputs have separate signal paths but share a sensor, excitation and ground. A common sensor failure can affect both.

## Harness

| Motherboard pin | Function | Destination |
|---|---|---|
| J304.1 | LEM_CH1 | R3/R4 and U4 for trip and signal faults, TP4 for probing |
| J304.2 | LEM_CH2 | R570 to ADS8688 AIN5, U505 pin 27 |
| J304.3 | LEM_5V | U9 excitation and R9 threshold supply |
| J304.4 | Sensor_Ret | Dedicated return conductor to quiet board GND |
| J301.33 | NC | Leave DRC26-40SA cavity 9 empty. Retire or individually insulate the old accumulator CH2 lead. |
| J301.62 | AUX_AN1 | VCU AIN4. Remove the accumulator CH1 lead from DRC26-40SA cavity 38 before reuse. |

J304 is a [Molex 43045-0400](https://www.molex.com/en-us/products/part-detail/0430450400). Check the keyed sensor-end connector by function. Do not join the accumulator signals or supply to the external LEM. J301.43/.44 still connect to J302.3/.4. The external test conductor path must be verified separately.

## CH1 threshold

For positive motoring current, CH1 produces 40 mV/A at 5 V. The nominal transfer and rising threshold, with a stiff source and zero comparator low voltage, are

    VCH1  = Usensor × (0.5 + 0.008 × I) + return offset
    Vtrip = LEM_5V × 2 × 10 / (24 + 10) × (1 + 6 / 4700)

[24 kΩ R9](https://www.lcsc.com/product-detail/C136924.html) and 10 kΩ R10 provide the ratiometric threshold. The 6 kΩ feedback term includes R11 and the R3/R4 parallel resistance. The nominal trip at TP4 is 2.9449 V or **11.12 A** at 5 V. The 360 V nominal assumption gives 13.89 A at 5 kW. This deliberately earlier setting gives about 2.77 A margin and can trigger at about 4.00 kW with sustained hard braking.

All 64 tolerance combinations of R3, R4 and R9–R12 give 10.94–11.30 A before sensor, offset, temperature, leakage, ground shift and dynamic errors. Verify the full error budget and timing before release. A 10 mV lower sensor supply at unchanged return raises trip by about 0.15 A. A +10 mV return shift at constant sensor supply lowers trip by about 0.25 A. Take R9 from J304.3 and tie R4/R10 to quiet ground near J304.4.

U4 retains the raw signal window of approximately 0.099–4.88 V at nominal supply. CH1 is rated for measurement to ±50 A. At 5 V its high clamp can reach 4.8 V. Check saturation, recovery and window margin at the actual vehicle current extremes and over supply and temperature. Do not assume the 5 V clamp limits hold unchanged across the supply range.

U9 drives the sensor from protected VP. U10 outputs 13 and 14 inhibit FAULT_OK outside the nominal 4.83–5.17 V board supply window. The two spare comparators have defined input levels and open outputs. R50, R51 and U11 were removed. U2 provides a common reference for U9 and the window, so this check does not detect all common reference faults or harness drops.

## CH2 telemetry

Set [ADS8688 AIN5](https://www.ti.com/lit/ds/symlink/ads8688.pdf) to 0–5.12 V with a 4.096 V reference. C17 is at the connector. Place R570 before the ADC-side clamp and C578. R570 and R592 use the same 13 kΩ part as R503. The matched return follows TI section 8.3.2. Verify U505 pin 26 stays within ±100 mV. C578 is 10 nF for a nominal 1.22 kHz RC corner. R578 biases an open signal low.

With AIN5 shorted to ground downstream of R570, the nominal load on CH2 is 13 kΩ in parallel with 100 kΩ, or 11.50 kΩ. The 1% low corner is 11.39 kΩ against the 10 kΩ minimum. This protection does not cover faults ahead of R570. Calibrate the complete input using zero and known currents. The 2.5 V midpoint and 10 mV/A sensitivity apply at the sensor at 5 V. EXC_MON measures a different rail. CH2 is rated to ±200 A.

With traction power isolated, verify connector polarity, current direction, channel identity, CH1 open/short response, sensor supply and return faults, trip and reset timing, and operation with VCU unpowered. Check that an open CH2 or a fault downstream of R570 does not inhibit the CH1 trip. Validate overload behavior and timing with an appropriate current fixture before vehicle release. ERC and netlist checks alone cannot establish compliance.
