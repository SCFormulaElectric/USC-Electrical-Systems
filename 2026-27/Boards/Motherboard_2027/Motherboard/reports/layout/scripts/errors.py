import json,sys,collections
for file in sys.argv[1:]:
 d=json.load(open(file))
 print(file, len(d['unconnected_items']),len(d['schematic_parity']),collections.Counter(v['type'] for v in d['violations']))
 for v in d['violations']:
  if v['severity']=='error' or v['type'] in ('track_dangling','via_dangling','silk_overlap','silk_over_copper'):print(v['type'],*[q['description']+'@'+str(tuple(q['pos'].values())) for q in v['items']])
