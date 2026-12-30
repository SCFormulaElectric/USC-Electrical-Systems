"""Compare the saved candidate reports to a second full geometry replay."""
from pathlib import Path
from collections import Counter
import json,csv,sys
a=Path('reports/layout')
b=Path(sys.argv[1])/a
rec={}
for f in ['copper','pads','parts','connectivity','envelopes']:
 def rows(p):return Counter(tuple(z[1:] if f=='copper' else z) for z in csv.reader(open(p/(f+'.csv'))))
 d=rows(a);e=rows(b)
 rec[f]=dict(count=sum(d.values())-1,multisets_equal=d==e)
 assert d==e,f
t=json.load(open(a/'verification.json'));u=json.load(open(b/'verification.json'))
rec.update(original=t.pop('board_sha256'),replayed=u.pop('board_sha256'),verification_equal=t==u,legend_equal=json.load(open(a/'legend.json'))==json.load(open(b/'legend.json')))
assert t==u and rec['legend_equal']
print(rec)
(a/'replay.json').write_text(json.dumps(rec,indent=2)+'\n')
