import json,sys,collections
for file in sys.argv[1:]:
 print(file)
 d=json.load(open(file))
 for key in ('unconnected_items','schematic_parity','violations'):
    vals=d.get(key,[])
    counts=collections.Counter((a['severity'],a['type']) for a in vals)
    print(key,len(vals),counts)
    for sev,k in counts:
        v=next(a for a in vals if a['type']==k)
        print(v['description'],*(e['description'] for e in v['items'][:3]))
