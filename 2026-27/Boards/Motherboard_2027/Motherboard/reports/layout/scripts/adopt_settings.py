"""Optional strict settings promotion after closing the KiCad editors. Refuse on drift."""
from pathlib import Path
import hashlib,json,os,tempfile
root=Path(__file__).resolve().parents[3]
L=root/'reports/layout'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise SystemExit(msg)
v=json.load(open(L/'verification.json'))
pro=root/'Motherboard.kicad_pro'
strict=L/'matched'/pro.name
if sha(pro)==v['project_sha256']:raise SystemExit('Strict settings already active.')
def preflight():
 require(not list(root.glob('~Motherboard*.lck')),'KiCad session still open. Preserve any edits and close it before adopting settings.')
 expected=(L/'baseline/original.kicad_pro').read_bytes().replace(
  b'"min_via_diameter": 0.5,', b'"min_via_diameter": 0.6,')
 require(pro.read_bytes()==expected,'Live project changed. Review the project diff manually.')
 require(sha(strict)==v['project_sha256'],'Settings snapshot changed.')
 for f,d in {**v['sources'],'Motherboard.kicad_pcb':v['board_sha256'],'Motherboard.kicad_dru':v['rules_sha256']}.items():
  require(sha(root/f)==d,'Review changes before adopting settings in '+f)
preflight()
with tempfile.NamedTemporaryFile(dir=root,delete=False) as tmp:tmp.write(strict.read_bytes())
os.chmod(tmp.name,pro.stat().st_mode & 0o777)
preflight()
os.replace(tmp.name,pro)
print('Applied verified classes and strict checks. The historical baseline in reports/layout/baseline/original.kicad_pro predates the 0.60 mm via minimum.')
