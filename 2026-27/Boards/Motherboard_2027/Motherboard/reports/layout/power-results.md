# Copper voltage drop and dissipation

Read with the [power review](power-review.md). The rows isolate each test load. They exclude contact, fuse, switch, shunt and harness resistances. Current points are sensitivity tests. A 70 µm result keeps the same geometry and via plating to isolate the copper effect.

| Copper leg at 85 °C | A | 35 µm mΩ | 35 µm mV | 35 µm mW | 70 µm mV |
|---|---:|---:|---:|---:|---:|
| J303.1 → F400 → Q401 → R401.1 | 8 | 1.161 | 9.3 | 74.3 | 4.6 |
|   | 12 | 1.161 | 13.9 | 167.2 | 7.0 |
|   | 15 | 1.161 | 17.4 | 261.3 | 8.7 |
|   | 25 | 1.161 | 29.0 | 725.8 | 14.5 |
| R401.2 → F430 → U403 → J303.3 plus J303.4 → .2 | 5 | 3.687 | 18.4 | 92.2 | 10.1 |
|   | 6 | 3.687 | 22.1 | 132.7 | 12.1 |
|   | 8 | 3.687 | 29.5 | 236.0 | 16.1 |
|   | 10 | 3.687 | 36.9 | 368.7 | 20.1 |
|   | 20 | 3.687 | 73.7 | 1474.7 | 40.3 |
| J303.5 → J303.6 | 6 | 0.289 | 1.7 | 10.4 | 0.9 |
|   | 7 | 0.289 | 2.0 | 14.2 | 1.0 |
|   | 15 | 0.289 | 4.3 | 65.1 | 2.2 |
|   | 25 | 0.289 | 7.2 | 180.8 | 3.6 |
| R401.2 → F404 → J301.20 | 2 | 38.825 | 77.7 | 155.3 | 39.8 |
|   | 4 | 38.825 | 155.3 | 621.2 | 79.6 |
|   | 5 | 38.825 | 194.1 | 970.6 | 99.5 |
| R401.2 → F406 → J301.42 | 1 | 20.189 | 20.2 | 20.2 | 10.5 |
|   | 2 | 20.189 | 40.4 | 80.8 | 21.0 |
|   | 3 | 20.189 | 60.6 | 181.7 | 31.6 |
| R401.2 → F407 → J301.51 | 1 | 27.520 | 27.5 | 27.5 | 14.1 |
|   | 2 | 27.520 | 55.0 | 110.1 | 28.2 |
|   | 3 | 27.520 | 82.6 | 247.7 | 42.3 |
| R401.2 → F410 → F401 → J301.1 | 0.1 | 657.972 | 65.8 | 6.6 | 33.6 |
|   | 0.2 | 657.972 | 131.6 | 26.3 | 67.3 |
| R401.2 → F411 → F402 → J301.4 | 0.1 | 666.034 | 66.6 | 6.7 | 34.5 |
|   | 0.2 | 666.034 | 133.2 | 26.6 | 69.1 |
| R401.2 → F411 → F403 → J301.18 | 0.75 | 303.300 | 227.5 | 170.6 | 117.6 |
|   | 1.5 | 303.300 | 454.9 | 682.4 | 235.2 |
| R401.2 → F411 → F405 → J301.25 | 2.5 | 74.657 | 186.6 | 466.6 | 93.9 |
|   | 5 | 74.657 | 373.3 | 1866.4 | 187.9 |
| R401.2 → F412 → F408 → J301.58 and .59 | 2.25 | 85.841 | 193.1 | 434.6 | 96.8 |
|   | 4.5 | 85.841 | 386.3 | 1738.3 | 193.7 |
| R401.2 → F409 → K106 → K105 → K104 → K107 → J301.53 | 1 | 111.732 | 111.7 | 111.7 | 65.5 |
|   | 2 | 111.732 | 223.5 | 446.9 | 131.0 |
|   | 3.9 | 111.732 | 435.8 | 1699.4 | 255.4 |

## Simultaneous sensitivity case

With 12 A through F400, including 8 A for the fan, and 7 A on the separate pump branch, main copper loses 167 mW, the local fan loop loses 236 mW and the pump pass-through loses 14 mW. The local copper contribution to fan drop is about 43.4 mV. The other 4 A of main load is undefined after the shunt. Downstream current sharing in the LV plane, off-board returns, supply impedance and contact heating require a loaded-board test.

## Mesh cross-check

| Source | Sink | 100 µm grid mΩ | 50 µm grid mΩ | Change |
|---|---|---:|---:|---:|
| J303.1 | F400.1 | 0.3585 | 0.3563 | -0.62% |
| F400.2 | Q401.2 | 0.4608 | 0.4529 | -1.72% |
| Q401.3 | R401.1 | 0.3420 | 0.3384 | -1.03% |
| R401.2 | F430.1 | 0.9484 | 0.9336 | -1.56% |
| F430.2 | U403.15 | 1.0699 | 1.0618 | -0.75% |
| U403.8+U403.9+U403.10+U403.12+U403.13+U403.14 | J303.3 | 1.2973 | 1.2983 | +0.08% |
| J303.4 | J303.2 | 0.3714 | 0.3651 | -1.68% |
| J303.5 | J303.6 | 0.2893 | 0.2852 | -1.40% |

Raster discretization can change the apparent width of a narrow diagonal. The grid comparison covers only the eight main, cooling and pump pair solves. Keep added uncertainty for fine auxiliary tracks. See [all pair results](power-dc.csv), [fine grid](power-dc-fine.csv), [70 µm sensitivity](power-dc-70um.csv) and [all segment lengths by width](power-dc-tracks.csv).
