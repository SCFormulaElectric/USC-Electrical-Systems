# J303 • Amphenol Sine ATP13-6PA-BM01

[STEP file](../../ECU_Libraries/Motherboard_IO.3dshapes/ATP13-6PA-BM01-fit.step) · [Footprint](../../ECU_Libraries/Motherboard_IO.pretty/Amphenol_ATP13-6PA-BM01_2x03_P6.70mm_RA.kicad_mod) · [Model source](scripts/j303_step.py)

![J303 installed in KiCad](views/J303.png)

**Local engineering fit model.** The [manufacturer product page](https://www.amphenol-sine.com/ATP13-6PA-BM01-6-Position-90%C2%B0-PCB-Flange-Mount-Receptacle-Pin-Keyed-A-Gold-Plated-No-Potting-Grey_p_16312.html) identifies a grey 90° keyed A receptacle with gold pins, a red flange seal and no potting. No official solid was located for this exact variant. Geometry comes from [Amphenol’s A1 drawing, sheet 1](https://www.amphenol-sine.com/pdf/datasheet/ATP13-6PA-BM01.pdf) and the product photos. The drawing marks all dimensions for reference.

- Pin 2 defines the footprint origin. The STEP axes are X right, negative Y toward the harness, positive Z above the component side. KiCad maps this to a +Y PCB exit with unit scale and zero offsets and rotations.
- STEP reimport verified the six Ø2.38 mm nominal contact positions at X −6.70, 0, +6.70 and PCB Y 0 and 7.00 mm. The rear row is 1–2–3 and the forward row is 6–5–4. Tail ends are 3.70 mm below the board top. The spacer has two bores centered at X ±14.025 mm on the rear row. The panel screw axes are 47.90 mm apart.
- The modeled envelope measures 60.60 × 46.70 mm in plan with a 36.50 mm flange height. It extends 42.20 mm toward the harness from pin 2, to Y197.80 mm on the board. The nominal panel datum is 23.50 mm ahead of pin 2. A modeled uncompressed seal projects beyond this datum.
- The exact vertical position of the flange relative to the board, seal section and compression, latch and key profiles, ribs, lead bends, boss depths, pin spacer and housing wall thicknesses are estimates. Do not use these details to machine a panel, check mating compatibility or certify a seal. Retain the [mechanical review](mechanical.md) holds and check a mated physical sample.
- To regenerate with CadQuery 2.6.1, execute `scripts/j303_step.py` using Python in an empty working directory. It writes the named STEP file and reimports it to check the envelope, six contact centers and screw passages.

A [solid interference test](scripts/j303_clearance.py) found 0.0 mm³ overlap with the nominal 1.60 mm laminate at the actual board edge after cutting all eight J303 holes. This screen excludes other components, solder, fasteners and production tolerances. Run the script in the STEP directory with the absolute path of [pads.csv](pads.csv) as its argument.

Only the J303 model block changed within each routed board and the associated local library footprint. The board geometry, nets, drills, placement and routing stayed byte-identical outside that block. Refilled DRC and schematic parity reports for both project settings matched the earlier findings.
