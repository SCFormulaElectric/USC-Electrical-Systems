import json,re,sys,pathlib
L=pathlib.Path('reports/layout')
if len(sys.argv)>1:
 order=[a.split()[1] for a in open(sys.argv[1]) if a.startswith('OPEN')]
else:order=[]
v=[]
for s in (L/'input.dat').read_text().splitlines():
 row=s.split()
 if len(row)==5:
  num,pri,w,pl,name=row;pri=int(pri)
  if name in order:pri=5
  if pri==60 and ('ADC' in name or 'NRST' in name or 'IMU' in name or 'PM_' in name or 'CAN' in name or 'FAN_' in name or 'PUMP_' in name or 'LED_' in name or 'RML_CHECK' in name):pri=15
  if name in ['/VCU/IMU_MOSI','/VCU/IMU_MISO','/VCU/IMU_SCK','/VCU/IMU_CS','/VCU/IMU_INT']:pri=0
  if name in ['/INV_12V','/Roll_12V','/Accum_12V','/Motec_12V','/DAQ_12V']:pri=65;w=0
  if name.startswith('/SDC_') and name!='/SDC_FEED':w=3
  if name=='/VCU/V7':w=3
  s=' '.join([num,str(pri),str(w),pl,name])
 v.append(s)
(L/'active.dat').write_text('\n'.join(v)+'\n')
