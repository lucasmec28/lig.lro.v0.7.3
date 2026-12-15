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
    'lro/base_medidas.py': '80906a5276493f841e372d0b41a0122bf8d56a912e5914809aa2d7f39508cb5b',
    'lro/base_w250_mc.py': 'bfa01c77a72caa9bef5c4d8a940e44577aa6c592c9ba679b87ebf9950ada22d1',
    'lro/base_analitica.py': '7f7c0ba8abe5292cf4cd45277c04d6fe21d71640aa2e0e731da3c92bfa2379fd',
    'lro/base_analitica_componentes.py': '2af724084e33dffd950d31aecff3d876ba193d3602d19309ea880581fcbf20cc',
    'lro/base_analitica_desenho.py': '336eb0e163d373621fad0c31574035c818ed81881e8a1e04f0f47eadace2b79d',
    'lro/base_analitica_mc.py': '6e8292f9c36574cbcd9fe6901f784666a48586b38f82299bf40b30f6dfa6b4dd',
    'lro/base_analitica_motor.js': 'bb01cfb9b1f39d05287d5934bcf25db97b81a786b1f937a21c0aa80cb5e1096c',
    'lro/base_analitica_ui.py': 'be491c2354c789bd4134404aa50f4eb27c0bccce4e331e46b099023220be4185',
    'lro/base_biaxial.py': 'd892623fd314028008d9ef9cd55b8e60ec37d47ae98fd1ba355fa63c78165c82',
    'lro/base_biaxial_componentes.py': '146c6e94d9490c19edb7974921f4cd4c05d35d64ce2a2cd15a867bbfa3c8228c',
    'lro/base_biaxial_desenho.py': '15fbcf2a0ca82e0e42842b42af5f5d9b718218093ba7bec749d297a362f605ad',
    'lro/base_biaxial_hastes.py': 'ef4ac3a47c7a39fa418d13efbbad8dfb2f5fa8c9b872751edd7ed106ebe1e8b7',
    'lro/base_biaxial_mc.py': '98eb88fc742a3b85de3b28f056de42bcbb2c2c654c1f0e93874bedb159b885e6',
    'lro/base_biaxial_placa.py': '1e62a7de98f2c5016bd7c9aac42226f92d8817f0487100a9d8be474f61f1308d',
    'lro/base_biaxial_ui.py': 'b96e2fff5c6c7df53ac980d70d95fd133f729738aa9ea2d6041d3b2346594802',
    'lro/base_uniaxial.py': '770626896df1778219080b51f492cb45c79dba0eb2387404fcb6f814ea1be5ec',
    'lro/base_uniaxial_desenho.py': '243e25300a3cfb95deaf6ba8fd0e6a9bf9793f3068ec2286f0f33b25c78a1424',
    'lro/base_uniaxial_mc.py': 'be54688d4c03a4d21f4bd30618d3f4ea30fbdbc8f4d4b07364dfd1b8b3986014',
    'lro/base_uniaxial_ui.py': '09a9a567984ca8fd1fad773ad8219d22f71ed856fb52a3860596d0f85377ac42',
    'lro/rotulada_analitica.py': '756d91ab96fa6cd43385009c12277ce5757b6b63098398381adb3f43e139ea8c',
    'lro/rotulada_analitica_mc.py': 'd9231978f532fb02e039dafafb610a392a02c2c13d65a30cdc9f85fe34e0834b',
    'lro/rotulada_analitica_ui.py': '99db1c14873b194f1fafbdcc1d305612c47e7a8eb5c667c2e5415b7957b23bcb',
    'lro/rotulada_componentes.py': 'e9ff6beffab83a8d602011e2385c538bd7a518ee0e0fa7cd9b6f8696dc39a83d',
    'lro/rotulada_painel.py': '6df90281a42218c643eb71aaad689b7990584d685f296fabef6e0041b6e33cbc',
}


CATALOGUE_FILES = {
    'app.py': '62a9c0c7f5b7f5452e84dd95481ddcafec50b3e00d8498bf1a06f80e3e80a4dc',
    'lro/catalogue_image.py': '24c66a892b0bbb5e4c92b2b843d03804202c0a005e20f2a371ce86a8975a961a',
    'lro/catalogue_ui.py': '33622bdad879fc066eb4c04a3965eeced617816170650dccb298a65294df6521',
    'lro/guided_selection.py': 'd4e5539a9081e7c76694e9d4a807d51d13b5cbfa35dc878830a952974f5f55bf',
}

DOUBLE_COVER_FILES = {
    'lro/dc_form.py': 'e551fa8d2ed2f3b964472a4ab3292d08de1e2ad440f1be3ea5f8ecf35df25373',
    'lro/dc_guidance.py': 'db42fca262fbb9844df14b0b074ed3e17277d8bd2f672487b6f52a8b8f669a21',
    'lro/dc_receivers.py': '242f7d66c04eff25af2f392a27123205d6d1b024ebec8353805cddd0704b8518',
    'lro/dc_report_summary.py': 'd313a466a3d2339862b4cb9b7d2739ad817bc8660b701efe90715ecfa438dd93',
    'lro/dc_rib.py': '7b3c0284229c158ad2f9c190a95f4b22c4919c3117cd408750d788ac1fe5b124',
    'lro/dc_rotation.py': 'ec1616323a6de3b48aee5d438f0c08ae1b4c71561605c16f367166b084855b02',
    'lro/double_cover.py': '06313c4104c60686844bf8a316a68f46f43b07d458ea178ecbe7d5188ac3f4b5',
    'lro/double_cover_drawing.py': '8545904b87245b7526389d5ddbc3f5e7bbbd816b0bdf473aae8ca64961310d81',
    'lro/double_cover_report.py': 'a330872569a4f9fcb0d92ae8aca7549be5d2513e8c1f2e32a763800710ba51b0',
    'lro/double_cover_transfer.py': '7f692d675e49f3c074db8f662e4a2fa9ce06a9a73150ac051e8a5b36827e3cad',
    'lro/double_cover_transfer_presentation.py': '4d22f7a2e050f31ff0c7d6ef408fd6dd32917e4b5167442897264d61ec884cbe',
    'lro/double_cover_ui.py': '29274cc7386dcfe4bdf7171e66a7fe5fe191659bef37bb68c969fbb179f37a79',
    'lro/vv.py': '4cf0c630ee0de7f9bb0bc5c45c8758cbc918004ba3b7c9c3044d6c36ed5fc2d9',
    'lro/vv_drawing.py': '00dcdad47219eeaff17c8de985ce8f071133ccd57ab645ca30c9601d630dd00b',
    'lro/vv_report.py': 'ff9e4f443258e2ce134a004373b211cde325d483d1c6534f5ac32796af7991cb',
    'lro/vv_ui.py': '4d9e1b7c122e73516bbc8fdfaee252d5c787c6516ded6718d507a629eea6d93f',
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
def prepare_code(archive_bytes, digest, addon_bytes, addon_digest, biaxial_files, cover_files, catalogue_files=None):
    """Uma extração privada por processo, reaproveitada nas interações da tela."""
    catalogue_files = CATALOGUE_FILES if catalogue_files is None else catalogue_files
    if sha256(archive_bytes).hexdigest() != digest:
        raise ValueError('O arquivo de código não corresponde a esta versão do app.py.')
    if sha256(addon_bytes).hexdigest() != addon_digest:
        raise ValueError('Extensão DG39 não corresponde a esta revisão.')
    # O Streamlit pode limpar o cache enquanto os módulos Python continuam vivos.
    loaded = getattr(sys.modules.get('lro'), '_lro_loaded_bundle', None)
    if loaded is not None and loaded[:2] == (digest, (addon_digest, tuple(sorted({**biaxial_files, **cover_files, **catalogue_files}.items())))):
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
                allowed = allowed or item.filename in cover_files or item.filename in catalogue_files or item.filename in biaxial_files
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
        install_sources(root, checkout / 'w_gusset_overlay', catalogue_files)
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
        root, holder = prepare_code(data, BUNDLE_SHA256, addon_data, ADDON_SHA256, BIAXIAL_FILES, DOUBLE_COVER_FILES, CATALOGUE_FILES)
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
    if str(archive_path.parent) not in sys.path:
        sys.path.append(str(archive_path.parent))
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import lro
    # Mantém a extração válida durante a vida dos módulos desta revisão.
    lro._lro_loaded_bundle = (BUNDLE_SHA256, (ADDON_SHA256, tuple(sorted({**BIAXIAL_FILES, **DOUBLE_COVER_FILES, **CATALOGUE_FILES}.items()))), root, holder)
    runpy.run_path(str(root / 'app.py'), run_name='__main__')


if __name__ == '__main__':
    main()
