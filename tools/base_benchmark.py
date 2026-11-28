"""Read the supplied DG1 experimental archive without changing source files.

This is validation tooling, not a structural solver or a design approval.
Excel caches and formulas are kept separately. Choosing a unit basis and an
elastic branch is explicit; no fit, sorting, extrapolation or source precedence
is applied on the user's behalf. Requires openpyxl only when reading XLSX.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
from typing import Literal
import xml.etree.ElementTree as ET
from zipfile import ZipFile

# International inch (0.0254 m), international pound (0.45359237 kg),
# standard gravity (9.80665 m/s2). No factor from a rounded Excel column.
KIP_N = 1000 * 0.45359237 * 9.80665
KIP_IN_NMM = KIP_N * 25.4
KSI_MPA = KIP_N / 25.4**2
KNOWN_SHA256 = 'bb1b237fe13de80f8d226cd786b580cb928befed685373f68a653810cf021ad6'
Basis = Literal['original_imperial', 'provided_si']


@dataclass(frozen=True)
class Cell:
    address: str
    value: float
    formula: str | None


@dataclass(frozen=True)
class Point:
    row: int
    moment_imperial: Cell
    moment_si: Cell
    response_original: Cell
    response_si: Cell | None


@dataclass(frozen=True)
class Curve:
    test: int
    name: str
    workbook: str
    workbook_sha256: str
    response: str
    points: tuple[Point, ...]
    unavailable_response_rows: tuple[int, ...] = ()
    declared_drift_unit: str | None = None
    drift_unit_source: str | None = None

    def values(self, *, basis: Basis, rows: list[int], branch_reference: str,
               drift_unit: str | None = None, height_mm: float | None = None):
        """Return selected points in N-mm, N or mm; retain original row order.

        `column_drift` becomes displacement at the load point, NOT base rotation.
        The ZIP's Data!C4 has no unit, but its linked chart explicitly says
        (lateral displacement/height) %. That declaration is read separately.
        """
        if basis not in ('original_imperial', 'provided_si'):
            raise ValueError('Escolha explicitamente a fonte de unidades.')
        if not isinstance(branch_reference, str) or not branch_reference.strip():
            raise ValueError('Identifique a fonte/critério do trecho elástico selecionado.')
        if not rows or any(type(r) is not int for r in rows) or rows != sorted(set(rows)):
            raise ValueError('Linhas únicas, crescentes e explícitas são obrigatórias.')
        by_row = {p.row: p for p in self.points}
        if not set(rows) <= by_row.keys():
            raise ValueError('Há linhas sem pontos nesta curva.')
        drift_scale = None
        if self.response == 'column_drift':
            if self.declared_drift_unit and drift_unit and self.declared_drift_unit != drift_unit:
                raise ValueError('A unidade informada conflita com a unidade declarada no gráfico.')
            drift_unit = self.declared_drift_unit or drift_unit
            if drift_unit not in ('percent', 'ratio', 'mm'):
                raise ValueError('A unidade de Column Drift não está declarada no cabeçalho; informe-a com fonte.')
            if drift_unit == 'mm':
                drift_scale = 1.
            else:
                _positive(height_mm, 'Altura até o ponto de carga')
                drift_scale = height_mm / (100 if drift_unit == 'percent' else 1)
        result = []
        for row in rows:
            p = by_row[row]
            mc = p.moment_imperial if basis == 'original_imperial' else p.moment_si
            moment = mc.value * (KIP_IN_NMM if basis == 'original_imperial' else 1e6)
            if self.response == 'column_drift':
                rc = p.response_original
                value = rc.value * drift_scale
            else:
                rc = p.response_original if basis == 'original_imperial' else p.response_si
                value = rc.value * (KIP_N if basis == 'original_imperial' else 1000)
            result.append({'row': row, 'moment_Nmm': moment, 'response': value,
                           'moment_cell': mc.address, 'response_cell': rc.address})
        if any(b['moment_Nmm'] <= a['moment_Nmm'] for a, b in zip(result, result[1:])):
            raise ValueError('O trecho selecionado não tem momentos crescentes; não será reordenado.')
        return {'test': self.test, 'curve': self.name, 'basis': basis,
                'workbook': self.workbook, 'workbook_sha256': self.workbook_sha256,
                'branch_reference': branch_reference,
                'response_quantity': 'load_point_displacement' if drift_scale is not None else 'tension_per_rod',
                'response_unit': 'mm' if drift_scale is not None else 'N',
                'drift_unit_adopted': drift_unit, 'drift_unit_source': self.drift_unit_source,
                'height_mm': height_mm, 'points': result}


def _positive(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(label + ': valor finito e positivo obrigatório.')


def _cell(raw, cached, address):
    value = cached[address].value
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{address}: valor numérico finito/cache ausente.')
    source = raw[address].value
    return Cell(address, float(value), source if isinstance(source, str) and source.startswith('=') else None)


def drift_definition(data: bytes):
    """Use the declared chart axis, only when its x-series references Data!C."""
    ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
          'c': 'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    with ZipFile(BytesIO(data)) as archive:
        for name in archive.namelist():
            if not name.startswith('xl/charts/chart') or not name.endswith('.xml'):
                continue
            root = ET.fromstring(archive.read(name))
            references = [r.text for r in root.findall('.//c:xVal/c:numRef/c:f', ns)]
            if not any(r and r.startswith('Data!$C$') for r in references):
                continue
            titles = [''.join(e.itertext()) for e in root.findall('.//c:valAx/c:title//a:p', ns)]
            if 'Column Drift (lateral displacement/height) %' in titles:
                return 'percent', name + ': Column Drift (lateral displacement/height) %'
    return None, None


def read_workbook(data: bytes, test: int, name: str) -> tuple[Curve, ...]:
    from openpyxl import load_workbook
    if test not in range(1, 8):
        raise ValueError('Ensaio desconhecido.')
    # Some files open on a chart sheet. Never use workbook.active.
    raw_book = load_workbook(BytesIO(data), data_only=False)
    cached_book = load_workbook(BytesIO(data), data_only=True)
    drift_unit, drift_source = drift_definition(data)
    try:
        raw, cached = raw_book['Data'], cached_book['Data']
        for address, expected in {'C4': 'Column Drift', 'D4': 'Moment (kip-in)',
                                  'E4': 'Moment (kN-m)'}.items():
            if raw[address].value != expected:
                raise ValueError(f'{name}!{address}: cabeçalho alterado.')
        if test == 3:
            headers = {'G4': 'Inner', 'L4': 'Outer', 'G5': 'kip in', 'H5': 'kip',
                       'I5': 'knM', 'J5': 'kn', 'L5': 'kip in', 'M5': 'kip',
                       'N5': 'knM', 'O5': 'kn'}
            specs = [('drift', 'column_drift', 'D', 'E', 'C', None),
                     ('inner', 'tension_per_rod', 'G', 'I', 'H', 'J'),
                     ('outer', 'tension_per_rod', 'L', 'N', 'M', 'O')]
        else:
            headers = {'F4': 'Anchor force (kips)', 'G4': 'Anchor force (kN)',
                       'F5': 'PER ROD', 'G5': 'PER ROD'}
            specs = [('drift', 'column_drift', 'D', 'E', 'C', None),
                     ('rod', 'tension_per_rod', 'D', 'E', 'F', 'G')]
        for address, expected in headers.items():
            if raw[address].value != expected:
                raise ValueError(f'{name}!{address}: cabeçalho alterado.')
        curves = []
        for label, response, mi, ms, ri, rs in specs:
            points = []
            unavailable = []
            for row in range(6, raw.max_row + 1):
                addresses = [f'{c}{row}' for c in (mi, ms, ri, rs) if c]
                if all(raw[a].value is None for a in addresses):
                    continue
                if rs and raw[f'{ri}{row}'].value is None and raw[f'{rs}{row}'].value is None:
                    # Some force histories end earlier than the drift history.
                    # Record the gap; never fill it with zero or interpolation.
                    _cell(raw, cached, f'{mi}{row}')
                    _cell(raw, cached, f'{ms}{row}')
                    unavailable.append(row)
                    continue
                if any(raw[a].value is None for a in addresses):
                    raise ValueError(f'{name}, curva {label}, linha {row}: ponto incompleto.')
                points.append(Point(row, _cell(raw, cached, f'{mi}{row}'),
                                    _cell(raw, cached, f'{ms}{row}'),
                                    _cell(raw, cached, f'{ri}{row}'),
                                    _cell(raw, cached, f'{rs}{row}') if rs else None))
            if not points:
                raise ValueError(f'{name}: curva {label} vazia.')
            curves.append(Curve(test, label, name, sha256(data).hexdigest(), response,
                                tuple(points), tuple(unavailable),
                                drift_unit if response == 'column_drift' else None,
                                drift_source if response == 'column_drift' else None))
        return tuple(curves)
    finally:
        raw_book.close()
        cached_book.close()


def metadata_text(data: bytes) -> str:
    # Text is for audit only. Geometry embedded in pictures is inspected visually.
    with ZipFile(BytesIO(data)) as archive:
        root = ET.fromstring(archive.read('word/document.xml'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    return '\n'.join(''.join(p.itertext()) for p in root.findall('.//w:p', ns))


def read_archive(path: Path):
    """Read known entries directly: never extract arbitrary archive paths."""
    data = Path(path).read_bytes()
    curves, records = [], []
    with ZipFile(BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if not n.endswith('/')]
        expected = {f'Test {n}/{prefix}_Test{n}.{ext}' for n in range(1, 8)
                    for prefix, ext in [('Data', 'xlsx'), ('Metadata', 'docx')]}
        if set(names) != expected or len(names) != len(expected):
            raise ValueError('Conteúdo do ZIP diferente dos 7 pares Data/Metadata esperados.')
        if any(i.file_size > 20_000_000 for i in archive.infolist()):
            raise ValueError('Entrada do ZIP maior que o limite de leitura.')
        for n in range(1, 8):
            workbook = f'Test {n}/Data_Test{n}.xlsx'
            doc = f'Test {n}/Metadata_Test{n}.docx'
            curves.extend(read_workbook(archive.read(workbook), n, workbook))
            md = archive.read(doc)
            records.append({'test': n, 'metadata': doc, 'metadata_sha256': sha256(md).hexdigest(),
                            'text': metadata_text(md)})
    return {'archive_sha256': sha256(data).hexdigest(),
            'matches_received_archive': sha256(data).hexdigest() == KNOWN_SHA256,
            'curves': tuple(curves), 'metadata': records}


def audit(bundle, *, unit_basis=None, unit_decision_source=None):
    """Report source discrepancies; this function never resolves them."""
    if unit_basis is not None and (unit_basis not in ('original_imperial','provided_si') or
                                  not isinstance(unit_decision_source,str) or not unit_decision_source.strip()):
        raise ValueError('A escolha de unidades deve ter fonte declarada.')
    summaries = []
    for c in bundle['curves']:
        differences = []
        for p in c.points:
            pairs = [(p.moment_imperial, p.moment_si, KIP_IN_NMM/1e6, 'moment_kNm')]
            if p.response_si:
                pairs.append((p.response_original, p.response_si, KIP_N/1000, 'force_kN_per_rod'))
            for original, si, factor, quantity in pairs:
                converted = original.value * factor
                if converted:
                    differences.append({'quantity': quantity, 'original_cell': original.address,
                                        'provided_si_cell': si.address, 'provided_si': si.value,
                                        'converted_si': converted, 'formula': si.formula,
                                        'percent_difference': 100*(si.value-converted)/abs(converted)})
        by_quantity = {}
        for row in differences:
            q = row['quantity']
            if q not in by_quantity or abs(row['percent_difference']) > abs(by_quantity[q]['percent_difference']):
                by_quantity[q] = row
        summaries.append({'test': c.test, 'curve': c.name, 'response': c.response,
                          'points': len(c.points), 'first_row': c.points[0].row,
                          'last_row': c.points[-1].row, 'workbook': c.workbook,
                          'unavailable_response_rows': list(c.unavailable_response_rows),
                          'declared_drift_unit': c.declared_drift_unit,
                          'drift_unit_source': c.drift_unit_source,
                          'workbook_sha256': c.workbook_sha256,
                          'max_unit_differences': by_quantity,
                          'decreasing_moment_rows': [b.row for a,b in zip(c.points,c.points[1:])
                                                    if b.moment_imperial.value < a.moment_imperial.value]})
    return {'archive_sha256': bundle['archive_sha256'],
            'matches_received_archive': bundle['matches_received_archive'],
            'scope': 'Auditoria dos dados de entrada; nenhuma simulação executada.',
            'unit_basis': unit_basis, 'unit_decision_source':unit_decision_source,
            'qualifies_base_connection': False,
            'curves': summaries,
            'metadata_files': [{k:v for k,v in m.items() if k != 'text'} for m in bundle['metadata']],
            'notes': ['Unidade de Column Drift obtida do eixo do gráfico vinculado, não presumida do cabeçalho.',
                      'Ensaio 3: Inner e Outer têm abscissas próprias; não alinhar por número da linha.',
                      'Forças apresentadas por barra, não soma do grupo.',
                      'Curvas cíclicas são envelopes; trecho elástico deve ter seleção documentada.']}


def compare_curve(selected, model_moments, model_responses):
    """Compare a selected experimental branch to explicit model predictions.

    Piecewise linear interpolation is applied only to MODEL results, at each
    experimental moment. No extrapolation, branch merging or approval threshold.
    Both quantities use selected's N/mm units and its per-rod definition.
    """
    from bisect import bisect_right
    if len(model_moments) != len(model_responses) or len(model_moments) < 2:
        raise ValueError('Informe pelo menos dois pontos correspondentes do modelo.')
    for value in [*model_moments, *model_responses]:
        if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value):
            raise ValueError('Resultado do modelo não finito.')
    if any(b <= a for a,b in zip(model_moments,model_moments[1:])):
        raise ValueError('Momentos do modelo devem ser estritamente crescentes.')
    points = selected['points']
    if not points:
        raise ValueError('Trecho experimental vazio.')
    errors = []
    for p in points:
        m = p['moment_Nmm']
        if m < model_moments[0] or m > model_moments[-1]:
            raise ValueError('O modelo não cobre todo o trecho; extrapolação não permitida.')
        i = min(bisect_right(model_moments, m)-1, len(model_moments)-2)
        f = (m-model_moments[i])/(model_moments[i+1]-model_moments[i])
        prediction = model_responses[i]+f*(model_responses[i+1]-model_responses[i])
        delta = prediction-p['response']
        errors.append({**p, 'model_response': prediction, 'difference': delta,
                       'percent_error': 100*delta/abs(p['response']) if p['response'] else None})
    max_ref = max(abs(p['response']) for p in points)
    max_error = max(abs(p['difference']) for p in errors)
    return {**{k:v for k,v in selected.items() if k != 'points'}, 'points': errors,
            'max_absolute_error': max_error,
            'rms_error': math.sqrt(sum(p['difference']**2 for p in errors)/len(errors)),
            'max_error_percent_of_peak_measured': 100*max_error/max_ref if max_ref else None,
            'acceptance_criterion': None, 'qualifies_base_connection': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--project-units',action='store_true',
                        help='Aplica ao ZIP recebido a decisão do usuário de 28/11/2026: conversões corretas das colunas originais.')
    args = parser.parse_args()
    bundle=read_archive(args.archive)
    if args.project_units and not bundle['matches_received_archive']:
        parser.error('A decisão registrada refere-se ao ZIP recebido; arquivo diferente.')
    report = audit(bundle,unit_basis='original_imperial' if args.project_units else None,
                   unit_decision_source=('Usuário, 28/11/2026: usar conversões corretas no app; o método da referência prevalece sobre conversões erradas.'
                                         if args.project_units else None))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps({'archive_sha256': report['archive_sha256'],
                      'curves': len(report['curves']), 'simulation_executed': False,
                      'output': str(args.output)}, ensure_ascii=False))
