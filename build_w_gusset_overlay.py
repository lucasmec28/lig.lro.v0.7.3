"""Rebuild the small local overlay without altering the historical base ZIP."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from hashlib import sha256
import re

ROOT=Path(__file__).resolve().parent
source=ROOT/'w_gusset_overlay'
archive=ROOT/'dg39_candidate.zip'
with ZipFile(archive) as z:entries={i.filename:z.read(i) for i in z.infolist() if not i.is_dir()}
for p in source.rglob('*'):
    if p.is_file() and p.suffix in ('.py','.json','.png'):entries[p.relative_to(source).as_posix()]=p.read_bytes()
temp=archive.with_suffix('.zip.tmp')
with ZipFile(temp,'w',ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(entries.items()):
        info=ZipInfo(name,(2026,11,26,0,0,0));info.compress_type=ZIP_DEFLATED;info.external_attr=0o100644<<16
        z.writestr(info,data)
temp.replace(archive)
p=ROOT/'app.py';text=p.read_text()
text=re.sub(r"ADDON_SHA256 = '[0-9a-f]+'", "ADDON_SHA256 = '"+sha256(archive.read_bytes()).hexdigest()+"'",text)
allowed=('app.py','lro/catalogue_ui.py','lro/guided_selection.py','data/catalogue_native.json',
         'data/catalogue_native/w_brace_gusset.png','lro/w_brace_gusset.py','lro/w_brace_gusset_ui.py',
         'lro/w_brace_gusset_drawing.py','lro/w_brace_gusset_report.py')
text=re.sub(r"allowed = item.filename in \([^\n]+?\) or \(len\(path.parts\)",
            'allowed = item.filename in '+repr(allowed)+' or (len(path.parts)',text)
text=text.replace("'dg39_top_column_candidate/direct4e_route.py'}", "'dg39_top_column_candidate/direct4e_route.py', 'lro/w_brace_gusset.py', 'lro/w_brace_gusset_ui.py', 'lro/w_brace_gusset_report.py', 'lro/w_brace_gusset_drawing.py', 'lro/guided_selection.py', 'data/catalogue_native.json', 'data/catalogue_native/w_brace_gusset.png'}")
p.write_text(text)
print('Overlay WWG-R01:',len(entries),'arquivos;',archive.stat().st_size,'bytes;',sha256(archive.read_bytes()).hexdigest())
