"""Rebuild the small local overlay without altering the historical base ZIP."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from hashlib import sha256
import re

ROOT=Path(__file__).resolve().parent
sources=(ROOT/'w_gusset_overlay', ROOT/'single_plate_overlay', ROOT/'end_plate_overlay', ROOT/'w_splice_overlay', ROOT/'base_analitica_overlay', ROOT/'double_cover_overlay')
archive=ROOT/'dg39_candidate.zip'
with ZipFile(archive) as z:entries={i.filename:z.read(i) for i in z.infolist() if not i.is_dir()}
for source in sources:
    for p in source.rglob('*'):
        if p.is_file() and p.suffix in ('.py','.json','.png','.js'):entries[p.relative_to(source).as_posix()]=p.read_bytes()
temp=archive.with_suffix('.zip.tmp')
with ZipFile(temp,'w',ZIP_DEFLATED,compresslevel=9) as z:
    for name,data in sorted(entries.items()):
        info=ZipInfo(name,(2026,11,26,0,0,0));info.compress_type=ZIP_DEFLATED;info.external_attr=0o100644<<16
        z.writestr(info,data)
temp.replace(archive)
p=ROOT/'app.py';text=p.read_text()
text=re.sub(r"ADDON_SHA256 = '[0-9a-f]+'", "ADDON_SHA256 = '"+sha256(archive.read_bytes()).hexdigest()+"'",text)
# A lista verificada do checkout também rege a distribuição compacta.
for name in re.findall(r"'(lro/[a-zA-Z0-9_]+\.(?:py|js))': '[0-9a-f]{64}'", text):
    if name not in entries:
        raise FileNotFoundError(f'Falta o módulo {name} para gerar a distribuição.')
    fingerprint = sha256(entries[name]).hexdigest()
    text = re.sub(r"('" + re.escape(name) + r"': ')[0-9a-f]{64}'",
                  lambda match: match.group(1) + fingerprint + "'", text)
allowed=('app.py','lro/catalogue_ui.py','lro/guided_selection.py','data/catalogue_native.json',
         'data/catalogue_native/w_brace_gusset.png','data/catalogue_native/end_plate_pinned.png','data/catalogue_native/end_plate_moment.png','lro/w_brace_gusset.py','lro/w_brace_gusset_ui.py',
         'lro/w_brace_gusset_drawing.py','lro/w_brace_gusset_report.py',
         'lro/engine.py','lro/single_plate_full_depth.py','lro/single_plate_detailing.py',
         'lro/additional_checks.py','lro/report.py',
         'lro/end_plate.py','lro/end_plate_ui.py','lro/end_plate_report.py',
         'lro/end_plate_drawing.py','lro/end_plate_presentation.py',
         'lro/end_plate_moment_summary.py','lro/end_plate_mre12_report.py',
         'lro/end_plate_prying.py','lro/end_plate_inclined.py','lro/end_plate_pinned_nv.py','lro/end_plate_pinned_report.py',
         'lro/w_splice.py','lro/w_splice_bolts.py','lro/w_splice_slip.py','lro/w_splice_nmv.py','lro/w_splice_nmv_ui.py','lro/w_splice_nmv_drawing.py','lro/w_splice_nmv_report.py',
         'lro/w_splice_biaxial.py','lro/w_splice_biaxial_checks.py','lro/w_splice_biaxial_drawing.py','lro/w_splice_biaxial_report.py','lro/w_splice_biaxial_ui.py','lro/w_splice_distribution.py',
         'data/catalogue_native/w_splice_conventional.png','data/catalogue_native/base_plate_w_analytical.png','data/catalogue_native/base_plate_pinned.png',
         'data/catalogue_native/base_w_biaxial.png','lro/base_biaxial.py','lro/base_biaxial_ui.py','lro/base_biaxial_componentes.py','lro/base_analitica.py','lro/base_analitica_ui.py','lro/base_analitica_motor.js',
         'lro/base_analitica_desenho.py','lro/base_analitica_mc.py','lro/pinned_base_plate_drawing.py',
         'lro/rotulada_analitica.py','lro/rotulada_componentes.py','lro/rotulada_analitica_mc.py','lro/rotulada_analitica_ui.py')
text=re.sub(r"allowed = item.filename in \([^\n]+?\) or \(len\(path.parts\)",
            'allowed = item.filename in '+repr(allowed)+' or (len(path.parts)',text)
required=set(allowed)|{'dg39_top_column_candidate/__init__.py','dg39_top_column_candidate/ui.py','dg39_top_column_candidate/direct4e_route.py'}
required_literal='{'+', '.join(repr(name) for name in sorted(required))+'}'
text=re.sub(r'required_addon = \{[^\n]+\}', 'required_addon = '+required_literal,text)
p.write_text(text)
print('Overlay WWG-R04 + SP-R01 + EP-NV-R03 + EP-M-R01 + WS-NMV-R03:',len(entries),'arquivos;',archive.stat().st_size,'bytes;',sha256(archive.read_bytes()).hexdigest())
