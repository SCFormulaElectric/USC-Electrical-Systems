from pathlib import Path
import base64,subprocess,sys
V=Path('reports/layout/views')
def gallery(names,k):
 out=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1600 '+str(534*((len(names)+1)//2))+'">']
 for i,n in enumerate(names):
  x,y=i%2*800,i//2*534
  f=V/('drills' if 'map' in n else 'layers')/('Motherboard-'+n+'.svg')
  out.append(f'<rect x="{x}" y="{y}" width="800" height="534" fill="#fff" stroke="#ced6da"/><text x="{x+14}" y="{y+24}" fill="#14394c" font-size="19" font-family="Helvetica">{n}</text>')
  out.append(f'<image x="{x+10}" y="{y+32}" width="780" height="490" xlink:href="data:image/svg+xml;base64,{base64.b64encode(f.read_bytes()).decode()}"/>')
 out.append('</svg>')
 subprocess.run(['rsvg-convert','-w','1600','-o',str(V/(k+'.png'))],input=''.join(out).encode(),check=True)
gallery(['F_Cu','In1_Cu','In2_Cu','B_Cu'],'copper')
gallery(['F_Mask','B_Mask','F_Paste','B_Paste','F_Silkscreen','B_Silkscreen'],'surfaces')
gallery(['Edge_Cuts','F_Fab','PTH-drl_map','NPTH-drl_map'],'assembly')
