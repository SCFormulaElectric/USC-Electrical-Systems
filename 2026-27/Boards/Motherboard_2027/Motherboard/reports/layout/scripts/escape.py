from pathlib import Path
import json
L=Path('reports/layout')
ls=(L/'refine-input.dat').read_text().splitlines()
row=next(s.split() for s in ls if ' U201.40 ' in s)
n,g=row[1:3]
idx=ls.index('0')
stub=[f'3 {n} {g} 1 37.7275 59.45 37.7275 60.6 0.1 track 0',f'3 {n} {g} 1 37.7275 60.6 37.6 60.7275 0.1 track 0',f'3 {n} {g} 1 37.6 60.7275 37.6 61.4 0.1 track 0',f'2 {n} {g} 7 37.6 61.4 0 0 0.30 via 0.30']
ls[idx:idx]=stub
(L/'escape.dat').write_text(''.join((f'{n} F.Cu '+ ' '.join(s.split()[4:8])+' 0.2\n') for s in stub[:3])+f'{n} via 37.6 61.4 37.6 61.4 0.6\n')
(L/'solve.dat').write_text('\n'.join(ls)+'\n')
