import json,pathlib,re
L=pathlib.Path('reports/layout')
o=json.load(open(L/'baseline/original.kicad_pro'))
d=o['board']['design_settings']
d['rules']['min_via_diameter']=0.6
d['rule_severities'].update(missing_courtyard='warning',footprint_type_mismatch='warning',footprint_filters_mismatch='warning',track_not_centered_on_via='warning',tuning_profile_track_geometries='warning')
d['track_widths']=[0.0,0.2,0.22,0.25,0.32,0.4,0.6,0.8,1.2,1.6,2.4,4]
d['via_dimensions']=[{'diameter':a,'drill':b} for a,b in [(0,0),(.6,.3),(.7,.35),(.9,.4)]]
d['diff_pair_dimensions']=[{'gap':g,'via_gap':.3,'width':w} for g,w in [(.0,.0),(.2,.32),(.4,.22)]]
n=o['net_settings']
for pr,(name,w,gap,patterns) in enumerate([
 ('Harness',1.2,.25,['/INV_12V','/DAQ_12V','/Motec_12V','/Accum_12V','/Roll_12V','/SDC_*','/Power Managment/Electronic Fuses/*_IN']),
 ('Motor',3.6,.25,['/FAN_12V','/PUMP_12V_FUSED','/Power Managment/FAN_FUSED']),
 ('Main',4.0,.25,['/LV_IN','/LV_12V','/Power Managment/ANODE_12V','/Power Managment/SHUNT_HI']),
 ('Rails',.45,.25,['/+3.3V','/VCU/+5V','/VCU/V7','/VCU/VIN_PROT','VP','5V','/USB_VBUS','/Transciever_12v']),
 ('Analog',.2,.25,['*ADC*','BRAKE_RAW','*LEM*','5V_REF','*SENSE','*VDDA*']),
 ('Switch',.8,.25,['/VCU/LOGIC_SW','/VCU/SW3','/VCU/SW5','*SW)*','*SWITCH*']),
 ('USB',.32,.20,['/USB_DP','/USB_DM']),
 ('CAN',.22,.40,['/VCU/C2H_PHY','/VCU/C2L_PHY','/CAN?_H','/CAN?_L'])]):
 c=dict(n['classes'][0]);c.update(name=name,priority=pr,track_width=w,diff_pair_width=w,diff_pair_gap=gap)
 n['classes'].append(c)
 n['netclass_patterns'] += [dict(netclass=name,pattern=x) for x in patterns]
# KiCad serializes the default class first and the others in name order.
n['classes'].sort(key=lambda c:(c['name']!='Default',c['name']))
pathlib.Path('Motherboard.kicad_pro').write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n')
pathlib.Path('Motherboard.kicad_dru').write_text("""(version 1)
(rule "Standard plated and nonplated drills"
 (constraint hole_size (min 0.30mm)))
(rule "Factory thermal array on eFuse EP25 only"
 (condition "A.Type == 'Pad' && A.Pad_Number == '25' && (A.Reference == 'F401' || A.Reference == 'F402' || A.Reference == 'F403' || A.Reference == 'F405' || A.Reference == 'F408')")
 (constraint hole_size (min 0.20mm)))
(rule "U202 factory LGA lands only"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.Reference == 'U202' && B.Reference == 'U202'")
 (constraint clearance (min 0.15mm)))
""")
