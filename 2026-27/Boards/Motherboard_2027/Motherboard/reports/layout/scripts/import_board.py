"""Build schematic-linked board from fresh KiCad XML; run from project root."""
import pcbnew as p, xml.etree.ElementTree as E, os, collections,sys
from pathlib import Path
L=Path('reports/layout')
x=E.parse(L/'baseline/base.xml')
libs={a.name[:-7]:str(a) for a in Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints').glob('*.pretty')}
libs.update({a.name[:-7]:str(a.absolute()) for a in Path('ECU_Libraries').glob('*.pretty')})
libs['easyeda2kicad']=libs['FSAE']=str(Path('../../../../FSAE_KiCad_Library/FSAE.pretty').resolve())
b=p.BOARD()
b.SetCopperLayerCount(4)
nets={}; pins={}
for n in x.findall('nets/net'):
    name=n.get('name')
    ni=p.NETINFO_ITEM(b,name); b.Add(ni); nets[name]=ni
    for a in n:
        pins[a.get('ref'),a.get('pin')]=ni,a
seen=set()
for i,c in enumerate(x.findall('components/comp')):
    ref=c.get('ref'); props={a.get('name'):a.get('value','') for a in c.findall('property')}
    if 'exclude_from_board' in props:continue
    fid=c.findtext('footprint'); lib,mod=fid.split(':',1)
    f=p.FootprintLoad(libs[lib],mod)
    assert f,(ref,fid)
    b.Add(f);f.SetFPIDAsString(fid)
    f.SetReference(ref); f.SetValue(c.findtext('value')); f.Reference().SetVisible(False);f.Value().SetVisible(False)
    f.SetSheetname(c.find('sheetpath').get('names'));f.SetSheetfile(props['Sheetfile'])
    f.SetPath(p.KIID_PATH(c.find('sheetpath').get('tstamps')+c.findtext('tstamps').split()[0]))
    f.SetDNP('dnp' in props); f.SetExcludedFromBOM('exclude_from_bom' in props); f.SetExcludedFromPosFiles('exclude_from_pos_files' in props)
    for a in c.findall('fields/field'):
        name=a.get('name')
        if name=='Footprint':continue
        f.SetField(name,a.text or '')
    f.SetPosition(p.VECTOR2I_MM(15+(i%26)*18,15+(i//26)*18))
    for pad in f.Pads():
        num=pad.GetNumber()
        if not num:continue
        if (ref,num) not in pins:
            print('unassigned',ref,num);continue
        ni,a=pins[ref,num]; pad.SetNet(ni)
        pad.SetPinFunction(a.get('pinfunction',''));pad.SetPinType(a.get('pintype',''))
        seen.add((ref,num))
print(len(nets),len(list(b.GetFootprints())),len(pins),len(seen),set(pins)-seen)
out=str(L/'checkpoints/import.kicad_pcb')
p.SaveBoard(out,b)
print('saved',out)
