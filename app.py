"""LRO Ligações: entrada local Streamlit com arquivos na raiz.

Usa o pacote histórico, a extensão e os módulos verificados desta revisão.
Nenhum código é baixado da internet na inicialização do aplicativo.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

import streamlit as st

BUNDLE_SHA256 = '370427cbcd169b2de9a0bc58c2d05e07419b80309e51d8bde30e08d64da33e99'
BUNDLE_NAME = 'codigo_lro.zip'
PACKAGE_ID = '0.9.73'
ADDON_NAME = 'dg39_candidate.zip'
ADDON_SHA256 = '78ea4b63bfaa46b4109e78ece78f8c5b34240045584fc6eb2b01742fbddb03ab'

# Os módulos versionados do checkout já estão incluídos na distribuição compacta.
BIAXIAL_FILES = {
    'lro/base_biaxial_componentes.py': '650d1eb7a841528e07da3fcd41af920889fec4ea42e9917fc1e09a2022c8ad63',
    'lro/base_biaxial_ui.py': '02d625560a09915c4cfec12e0b5aceeae2c12d029fe77e43c808f0e3cef49706',
}


DOUBLE_COVER_FILES = {
    'lro/dc_form.py': 'e551fa8d2ed2f3b964472a4ab3292d08de1e2ad440f1be3ea5f8ecf35df25373',
    'lro/dc_guidance.py': 'db42fca262fbb9844df14b0b074ed3e17277d8bd2f672487b6f52a8b8f669a21',
    'lro/dc_receivers.py': '242f7d66c04eff25af2f392a27123205d6d1b024ebec8353805cddd0704b8518',
    'lro/dc_report_summary.py': 'd313a466a3d2339862b4cb9b7d2739ad817bc8660b701efe90715ecfa438dd93',
    'lro/dc_rib.py': '7b3c0284229c158ad2f9c190a95f4b22c4919c3117cd408750d788ac1fe5b124',
    'lro/dc_rotation.py': 'ec1616323a6de3b48aee5d438f0c08ae1b4c71561605c16f367166b084855b02',
    'lro/double_cover.py': 'ef8eb5e8ce9a5f06f9daa7ae081141b6419e4fd7cf5d588f118e5d1769f5a10a',
    'lro/double_cover_drawing.py': '8545904b87245b7526389d5ddbc3f5e7bbbd816b0bdf473aae8ca64961310d81',
    'lro/double_cover_report.py': 'a330872569a4f9fcb0d92ae8aca7549be5d2513e8c1f2e32a763800710ba51b0',
    'lro/double_cover_transfer.py': '7f692d675e49f3c074db8f662e4a2fa9ce06a9a73150ac051e8a5b36827e3cad',
    'lro/double_cover_transfer_presentation.py': '4d22f7a2e050f31ff0c7d6ef408fd6dd32917e4b5167442897264d61ec884cbe',
    'lro/double_cover_ui.py': '29274cc7386dcfe4bdf7171e66a7fe5fe191659bef37bb68c969fbb179f37a79',
}


def install_sources(root, folder, files):
    for name, expected in files.items():
        target = root / name
        if target.is_file() and sha256(target.read_bytes()).hexdigest() == expected:
            continue
        source = folder / name
        if not source.is_file():
            raise ValueError('Fonte ausente: ' + name)
        data = source.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError('Fonte ausente ou incompatível: ' + name)
        target.write_bytes(data)



def install_biaxial(root, checkout, files):
    install_sources(root, checkout / 'base_analitica_overlay', files)


@st.cache_resource(show_spinner=False)
def prepare_code(archive_bytes, digest, addon_bytes, addon_digest, biaxial_files, cover_files):
    """Uma extração privada por processo, reaproveitada nas interações da tela."""
    if sha256(archive_bytes).hexdigest() != digest:
        raise ValueError('O arquivo de código não corresponde a esta versão do app.py.')
    if sha256(addon_bytes).hexdigest() != addon_digest:
        raise ValueError('Extensão DG39 não corresponde a esta revisão.')
    # O Streamlit pode limpar o cache enquanto os módulos Python continuam vivos.
    loaded = getattr(sys.modules.get('lro'), '_lro_loaded_bundle', None)
    if loaded is not None and loaded[:2] == (digest, (addon_digest, tuple(sorted({**biaxial_files, **cover_files}.items())))):
        _, _, root, holder = loaded
        if root.is_dir():
            return root, holder
    holder = TemporaryDirectory(prefix='lro973coverplate_')
    root = Path(holder.name)
    try:
        with ZipFile(BytesIO(archive_bytes)) as archive:
            seen = set()
            for item in archive.infolist():
                path = PurePosixPath(item.filename)
                # Reject Windows paths and symlinks as well as POSIX traversal.
                if (path.is_absolute() or '..' in path.parts
                        or '\\' in item.filename or ':' in item.filename
                        or not path.parts or item.filename in seen
                        or (item.external_attr >> 16) & 0o170000 == 0o120000):
                    raise ValueError('Caminho inválido no arquivo de código.')
                seen.add(item.filename)
            if archive.testzip() is not None:
                raise ValueError('Arquivo de código corrompido.')
            archive.extractall(root)
        for name in ('lro/welded_coverplate_splice.py', 'lro/welded_coverplate_ui.py', 'lro/welded_coverplate_report.py', 'lro/welded_coverplate_drawing.py', 'app.py', 'lro/models.py', 'lro/double_cover_ui.py',
                     'lro/double_angle_candidates.py', 'lro/double_angle_candidates_ui.py',
                     'lro/guided_selection.py', 'lro/catalogue_ui.py', 'lro/visual_identity.py',
                     'lro/catalogue_image.py', 'data/catalogue_image_component/index.html',
                     'data/catalogue_native.json', 'docs/WELDED_COVERPLATE0973_MANIFEST.json',
                     'lro/end_plate_ui.py', 'data/profiles.json',
                     'lro/w_splice_slip.py','lro/w_splice_conventional.py','lro/bolted_seat.py','lro/seated_variants.py','lro/seated_variants_ui.py','lro/seated_variants_drawing.py','lro/seated_variants_report.py', 'lro/package_identity.py', 'lro/beam_direct_seat.py', 'lro/beam_direct_seat_ui.py', 'lro/beam_direct_seat_presentation.py', 'lro/beam_direct_seat_drawing.py', 'lro/beam_direct_seat_report.py', 'lro/channel_upper_washer.py','lro/channel_base_plate.py','lro/channel_base_plate_ui.py','lro/channel_catalog.py','data/gerdau_u.json'):
            if not (root / name).is_file():
                raise ValueError('Arquivo obrigatório ausente: ' + name)
        # Extensão pequena, local e versionada; não altera o bundle histórico.
        with ZipFile(BytesIO(addon_bytes)) as addon:
            seen_addon = set()
            for item in addon.infolist():
                path = PurePosixPath(item.filename)
                allowed = item.filename in ('app.py', 'lro/catalogue_ui.py', 'lro/guided_selection.py', 'data/catalogue_native.json', 'data/catalogue_native/w_brace_gusset.png', 'data/catalogue_native/end_plate_pinned.png', 'data/catalogue_native/end_plate_moment.png', 'lro/w_brace_gusset.py', 'lro/w_brace_gusset_ui.py', 'lro/w_brace_gusset_drawing.py', 'lro/w_brace_gusset_report.py', 'lro/engine.py', 'lro/single_plate_full_depth.py', 'lro/single_plate_detailing.py', 'lro/additional_checks.py', 'lro/report.py', 'lro/end_plate.py', 'lro/end_plate_ui.py', 'lro/end_plate_report.py', 'lro/end_plate_drawing.py', 'lro/end_plate_presentation.py', 'lro/end_plate_moment_summary.py', 'lro/end_plate_mre12_report.py', 'lro/end_plate_prying.py', 'lro/end_plate_inclined.py', 'lro/end_plate_pinned_nv.py', 'lro/end_plate_pinned_report.py', 'lro/w_splice.py', 'lro/w_splice_bolts.py', 'lro/w_splice_slip.py', 'lro/w_splice_nmv.py', 'lro/w_splice_nmv_ui.py', 'lro/w_splice_nmv_drawing.py', 'lro/w_splice_nmv_report.py', 'lro/w_splice_biaxial.py', 'lro/w_splice_biaxial_checks.py', 'lro/w_splice_biaxial_drawing.py', 'lro/w_splice_biaxial_report.py', 'lro/w_splice_biaxial_ui.py', 'lro/w_splice_distribution.py', 'data/catalogue_native/w_splice_conventional.png', 'data/catalogue_native/base_plate_w_analytical.png', 'data/catalogue_native/base_plate_pinned.png', 'data/catalogue_native/base_w_biaxial.png', 'lro/base_biaxial.py', 'lro/base_biaxial_ui.py', 'lro/base_biaxial_componentes.py', 'lro/base_analitica.py', 'lro/base_analitica_ui.py', 'lro/base_analitica_motor.js', 'lro/base_analitica_desenho.py', 'lro/base_analitica_mc.py', 'lro/pinned_base_plate_drawing.py', 'lro/rotulada_analitica.py', 'lro/rotulada_componentes.py', 'lro/rotulada_analitica_mc.py', 'lro/rotulada_analitica_ui.py') or (len(path.parts) == 2 and path.parts[0] == 'dg39_top_column_candidate' and path.suffix == '.py')
                allowed = allowed or item.filename in cover_files
                if (not allowed or path.is_absolute() or '..' in path.parts
                        or '\\' in item.filename or ':' in item.filename
                        or item.filename in seen_addon
                        or (item.external_attr >> 16) & 0o170000 == 0o120000):
                    raise ValueError('Caminho inválido na extensão DG39.')
                seen_addon.add(item.filename)
            required_addon = {'app.py', 'data/catalogue_native.json', 'data/catalogue_native/base_plate_pinned.png', 'data/catalogue_native/base_plate_w_analytical.png', 'data/catalogue_native/base_w_biaxial.png', 'data/catalogue_native/end_plate_moment.png', 'data/catalogue_native/end_plate_pinned.png', 'data/catalogue_native/w_brace_gusset.png', 'data/catalogue_native/w_splice_conventional.png', 'dg39_top_column_candidate/__init__.py', 'dg39_top_column_candidate/direct4e_route.py', 'dg39_top_column_candidate/ui.py', 'lro/additional_checks.py', 'lro/base_analitica.py', 'lro/base_analitica_desenho.py', 'lro/base_analitica_mc.py', 'lro/base_analitica_motor.js', 'lro/base_analitica_ui.py', 'lro/base_biaxial.py', 'lro/base_biaxial_componentes.py', 'lro/base_biaxial_ui.py', 'lro/catalogue_ui.py', 'lro/end_plate.py', 'lro/end_plate_drawing.py', 'lro/end_plate_inclined.py', 'lro/end_plate_moment_summary.py', 'lro/end_plate_mre12_report.py', 'lro/end_plate_pinned_nv.py', 'lro/end_plate_pinned_report.py', 'lro/end_plate_presentation.py', 'lro/end_plate_prying.py', 'lro/end_plate_report.py', 'lro/end_plate_ui.py', 'lro/engine.py', 'lro/guided_selection.py', 'lro/pinned_base_plate_drawing.py', 'lro/report.py', 'lro/rotulada_analitica.py', 'lro/rotulada_analitica_mc.py', 'lro/rotulada_analitica_ui.py', 'lro/rotulada_componentes.py', 'lro/single_plate_detailing.py', 'lro/single_plate_full_depth.py', 'lro/w_brace_gusset.py', 'lro/w_brace_gusset_drawing.py', 'lro/w_brace_gusset_report.py', 'lro/w_brace_gusset_ui.py', 'lro/w_splice.py', 'lro/w_splice_biaxial.py', 'lro/w_splice_biaxial_checks.py', 'lro/w_splice_biaxial_drawing.py', 'lro/w_splice_biaxial_report.py', 'lro/w_splice_biaxial_ui.py', 'lro/w_splice_bolts.py', 'lro/w_splice_distribution.py', 'lro/w_splice_nmv.py', 'lro/w_splice_nmv_drawing.py', 'lro/w_splice_nmv_report.py', 'lro/w_splice_nmv_ui.py', 'lro/w_splice_slip.py'}
            if not required_addon.difference(biaxial_files).issubset(seen_addon) or addon.testzip() is not None:
                raise ValueError('Extensão DG39 incompleta ou corrompida.')
            addon.extractall(root)
        checkout = Path(__file__).resolve().parent
        install_biaxial(root, checkout, biaxial_files)
        install_sources(root, checkout / 'double_cover_overlay', cover_files)
        identity = runpy.run_path(str(root / 'lro/package_identity.py'))
        if identity.get('PACKAGE_ID') != PACKAGE_ID:
            raise ValueError('Identidade do pacote de revisao incompativel.')
    except Exception:
        holder.cleanup()
        raise
    return root, holder


def main():
    archive_path = Path(__file__).resolve().with_name(BUNDLE_NAME)
    if not archive_path.is_file():
        st.error('Falta codigo_lro.zip. Descompacte o pacote completo e mantenha esse ZIP '
                 'na mesma pasta de app.py e requirements.txt.')
        st.stop()
    try:
        data = archive_path.read_bytes()
        if sha256(data).hexdigest() != BUNDLE_SHA256:
            raise ValueError('app.py e codigo_lro.zip são de pacotes diferentes ou o ZIP foi alterado.')
        addon_data = Path(__file__).resolve().with_name(ADDON_NAME).read_bytes()
        root, holder = prepare_code(data, BUNDLE_SHA256, addon_data, ADDON_SHA256, BIAXIAL_FILES, DOUBLE_COVER_FILES)
    except (OSError, ValueError, BadZipFile) as exc:
        st.error('Não foi possível abrir o pacote LRO: ' + str(exc))
        st.info('Use os arquivos da mesma revisao e reinicie o app local.')
        st.stop()

    # Uma atualização deve iniciar um novo processo, sem misturar módulos antigos.
    for name, module in tuple(sys.modules.items()):
        if name in ('lro','dg39_top_column_candidate') or name.startswith(('lro.', 'dg39_top_column_candidate.', 'stiffened_base_app_candidate_20261017', 'stiffened_base_kernels_candidate_20261017')):
            module_file = getattr(module, '__file__', None)
            if module_file and not Path(module_file).resolve().is_relative_to(root):
                st.error('Uma versão anterior está carregada. Reinicie o app no Streamlit '
                         'para abrir todos os modulos desta revisao juntos.')
                st.stop()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import lro
    # Mantém a extração válida durante a vida dos módulos desta revisão.
    lro._lro_loaded_bundle = (BUNDLE_SHA256, (ADDON_SHA256, tuple(sorted({**BIAXIAL_FILES, **DOUBLE_COVER_FILES}.items()))), root, holder)
    runpy.run_path(str(root / 'app.py'), run_name='__main__')


if __name__ == '__main__':
    main()
