"""Prepare a read-only result for an ordinary Streamlit base project from a completed full model."""

import json
import math
from pathlib import Path

from base_plate_overlay.lro.base_mef_result import (
    SCHEMA,
    project_digest,
    read_for_project,
)
from .plane_cuts import UnsupportedSection
from .current import from_app_export, read_project
from .inspect_current import verified_run
from . import (
    anchor_nodal,
    lateral_cjp,
    plate_strength_field,
    bearing_balance,
    unit_welds,
    wing_moment,
)


def report(directory, project, supplement):
    from dataclasses import asdict
    from lro.column_base_weld import cjp_resistance, fillet_line_resistance
    from lro.models import STEELS

    case, hardware = (
        read_project(project)
        if supplement is None
        else from_app_export(project, supplement)
    )
    run, mesh = verified_run(directory)
    expected = case.to_dict()
    same_case = (
        expected["connection_type"] == mesh["input"]["connection_type"]
        and expected["local"] == mesh["input"]["local"]
        and expected["base"]["connection"] == mesh["input"]["base"]["connection"]
    )
    if not same_case or asdict(hardware) != mesh["assembly"] or mesh["symmetry_y"]:
        raise ValueError(
            "A montagem, o projeto ou a geometria completa divergem da solução."
        )
    if hardware.shear_path != "anchor_bearing" or case.stiffener_detail not in (
        "web",
        "flange",
        "both",
    ):
        raise ValueError("Este relatório requer nervuras e contato direto haste–furo.")
    node_count, element_count = len(mesh["nodes"]), len(mesh["elements"])
    frd = run["output_sha256"]["frd"]
    del mesh
    directory = Path(directory)

    limitations = []

    def record(name, digest_key, get, required=()):
        file = directory / (name + ".json")
        if file.exists():
            data = json.loads(file.read_bytes())
            if all(k in data for k in required) and digest_key(data) == frd:
                return data
        data = get()
        if digest_key(data) != frd:
            raise ValueError("Resultado de componente incompatível com o campo global.")
        file.write_text(json.dumps(data, allow_nan=False) + "\n")
        return data

    def fillets():
        items = unit_welds.review_fillets(directory)
        items["governing_unit_per_side"] = unit_welds.fillet_summary(items)
        return items

    try:
        wing = record(
            "wing",
            lambda v: v["run"]["output_sha256"]["frd"],
            lambda: wing_moment.review(directory),
            ("full_width_contact_Fz_by_interface_N",),
        )
        contacts = wing["full_width_contact_Fz_by_interface_N"]
    except UnsupportedSection:
        wing = {"wings": {}}
        contacts = bearing_balance.current(directory)[
            "vertical_force_on_modeled_upper_N"
        ]
        limitations.append(
            "O plano da face da mesa cruza o apoio de uma ferragem ou uma célula curva. O momento do balanço requer integração específica dessa seção."
        )
    # All shanks use the same final solver file. An incomplete inventory cannot form a project result.
    anchors = record(
        "all_anchors",
        lambda v: next(iter(v["anchors"].values()))["solution_frd_sha256"],
        lambda: anchor_nodal.review(directory, all_anchors=True),
    )
    if len(anchors["anchors"]) != case.count or any(
        v["solution_frd_sha256"] != frd for v in anchors["anchors"].values()
    ):
        raise ValueError("Inventário de hastes incompatível com o modelo.")
    fillet = record(
        "unit_welds",
        lambda v: v["output_sha256"]["frd"],
        fillets,
        ("governing_unit_per_side",),
    )
    has_cjp = case.stiffener_detail in ("flange", "both")
    if has_cjp:
        cjps = record(
            "unit_cjp",
            lambda v: v["outputs"]["frd"],
            lambda: lateral_cjp.review(directory),
        )
    rows = []

    def add(member, quantity, value, unit):
        rows.append([member, quantity, value, unit])

    for side, w in wing["wings"].items():
        add(
            "Balanço x " + ("+" if side == "1" else "−"),
            "Momento integrado no aço",
            w["steel_total_Nmm"] / 1e6,
            "kN·m",
        )
        add(
            "Balanço x " + ("+" if side == "1" else "−"),
            "Momento pelas reações",
            w["recovered_contact"]["hardware_and_grout_Nmm"] / 1e6,
            "kN·m",
        )
        add(
            "Balanço x " + ("+" if side == "1" else "−"),
            "Diferença relativa entre o corte e as reações",
            w["recovered_contact"]["relative_difference_to_steel_percent"],
            "%",
        )
    for key, label in (
        ("grout", "Grout"),
        ("lower_nuts", "Porcas de nivelamento"),
        ("washers", "Arruelas superiores"),
        ("shaft_bearing", "Hastes–furos"),
    ):
        add(
            label,
            "Ação vertical na placa, positiva para cima",
            contacts[key] / 1000,
            "kN",
        )
    tensile_rd = case.base.anchor_steel_rd
    for name, a in anchors["anchors"].items():
        f = a["nodal_section_N_Nmm"]
        add(name, "Axial na face inferior da placa, tração positiva", f[2] / 1000, "kN")
        add(
            name,
            "Cortante resultante na mesma seção",
            math.hypot(f[0], f[1]) / 1000,
            "kN",
        )
        add(
            name,
            "Momento fletor resultante na mesma seção",
            math.hypot(f[3], f[4]) / 1e6,
            "kN·m",
        )
        if tensile_rd > 0:
            add(
                name,
                "Ruptura do aço por tração axial na seção z = 0",
                max(0.0, f[2]) / tensile_rd,
                "Sd/Rd",
            )
    if tensile_rd <= 0:
        limitations.append(
            "A área roscada e a resistência à ruptura da haste são necessárias para o índice axial. As forças e os momentos da haste estão na tabela."
        )
    governing_fillet = 0.0
    for joint, sides in fillet["governing_unit_per_side"].items():
        val = max(sides.values(), key=lambda r: r["demand_N_mm"])
        governing_fillet = max(governing_fillet, val["demand_N_mm"])
        lo, hi = val["interval_from_root_mm"]
        add(
            joint,
            f"Filete, esforço médio por comprimento de {lo:g} a {hi:g} mm",
            val["demand_N_mm"],
            "N/mm",
        )
    if case.rib_weld_fu is not None:
        rd = fillet_line_resistance(case.rib_fillet_leg, case.rib_weld_fu)
        add(
            "Filetes",
            "Maior índice global por comprimento unitário",
            governing_fillet / rd,
            "Sd/Rd",
        )
    else:
        limitations.append(
            "Para obter o índice dos filetes, informe a resistência do metal de solda no projeto e recalcule."
        )
    if has_cjp:
        section = None
        if case.rib_steel in STEELS and case.column_weld.column_steel in STEELS:
            section = cjp_resistance(
                1.0,
                case.flange_stiffener_t,
                case.column.tf,
                STEELS[case.rib_steel].fy,
                STEELS[case.column_weld.column_steel].fy,
            )
        else:
            limitations.append(
                "Para obter os índices das juntas de topo, informe os aços das nervuras e da coluna no projeto e recalcule."
            )
        for joint, traces in cjps["joints"].items():
            for key, label in (
                ("normal_N_per_mm", "Normal com sinal"),
                ("shear_N_per_mm", "Cisalhamento resultante"),
            ):
                u = max(
                    (u for r in traces.values() for u in r["unit_lengths"]),
                    key=lambda u: abs(u[key]),
                )
                lo, hi = u["height_mm"]
                add(
                    joint,
                    f"Penetração total, {label.lower()} de {lo:g} a {hi:g} mm",
                    u[key],
                    "N/mm",
                )
                if section is not None:
                    rd = section[
                        "R_normal_N" if key == "normal_N_per_mm" else "R_shear_N"
                    ]
                    add(
                        joint,
                        f"{label}, índice individual do trecho de {lo:g} a {hi:g} mm",
                        abs(u[key]) / rd,
                        "Sd/Rd",
                    )
    if case.stiffener_detail == "both":
        field = record(
            "plate_net_app",
            lambda v: v["frd_sha256"],
            lambda: plate_strength_field.evaluate(
                directory, allow_partial=True, net_sections=True
            ),
        )
        peak = field["governing"]
        if field.get("physical_ligaments"):
            limitations.append(
                "Nas faixas perfuradas, a integração trata cada ligamento separadamente e exclui o diâmetro do furo de fabricação. O campo elástico provém da montagem com contato ajustado haste–furo."
            )
        if field.get("missing_windows"):
            limitations.append(
                "Faixas que cruzam furação ou elementos curvos, excluídas do máximo reportado: "
                + ", ".join(field["missing_windows"])
                + "."
            )
        if peak is not None:
            face = "inferior" if peak["face"] == "bottom" else "superior"
            add(
                "Chapa · " + peak["window"],
                "Equivalente em plano na face " + face + " da faixa",
                peak["equivalent_in_plane_MPa"],
                "MPa",
            )
            from lro.base_plate import G1

            add(
                "Chapa · " + peak["window"],
                "Indicador elástico da faixa em relação a fy/γa1",
                peak["equivalent_in_plane_MPa"] / (case.base.fy / G1),
                "σeq/(fy/γa1)",
            )
    else:
        limitations.append(
            "A leitura da chapa nas faixas desta revisão está definida para a montagem com seis nervuras."
        )
    assembly = [
        ["Cálculo", "Nós", node_count, "nós"],
        ["Cálculo", "Elementos sólidos", element_count, "elementos"],
        [
            "Cálculo",
            "Resíduo normalizado de equilíbrio global",
            run["normalized_equilibrium_error"],
            "1",
        ],
        ["Placa", "Comprimento", case.L, "mm"],
        ["Placa", "Largura", case.B, "mm"],
        ["Placa", "Espessura", case.tp, "mm"],
        ["Furação", "Diâmetro físico", hardware.plate_hole, "mm"],
        ["Haste", "Diâmetro elástico ajustado", case.rod_pitch_diameter, "mm"],
        ["Arruela", "Lado", case.anchor_washer_side, "mm"],
        ["Arruela", "Espessura", case.anchor_washer_t, "mm"],
        ["Grout", "Espessura", case.grout_t, "mm"],
        ["Arruela", "Furo", hardware.washer_hole, "mm"],
        ["Porca inferior", "Diâmetro de apoio", hardware.lower_nut_diameter, "mm"],
        ["Porca inferior", "Altura", hardware.lower_nut_height, "mm"],
        ["Porca superior", "Área de apoio", hardware.nut_bearing_area, "mm²"],
        ["Porca superior", "Altura", hardware.nut_height, "mm"],
        ["Aço", "Módulo de elasticidade", case.steel_E, "MPa"],
        ["Grout", "Módulo de elasticidade", case.grout_E, "MPa"],
        ["Concreto", "Módulo de elasticidade", case.concrete_E, "MPa"],
    ]
    for name, nu in (
        ("Aço", case.steel_nu),
        ("Concreto", case.concrete_nu),
        ("Grout", case.grout_nu),
    ):
        assembly.append([name, "Coeficiente de Poisson", nu, "1"])
    packet = dict(
        schema=SCHEMA,
        qualified_for_design=False,
        project_sha256=project_digest(project),
        model_sha256=run["model_sha256"],
        input_sha256=run["input_sha256"],
        frd_sha256=frd,
        rows=rows,
        limitations=limitations,
        hardware_reference=hardware.hardware_reference,
        assembly=assembly,
    )
    return read_for_project(json.dumps(packet, allow_nan=False), project)


def write_report(directory, project, supplement, output):
    from tempfile import NamedTemporaryFile

    result = report(directory, project, supplement)
    path = Path(output)
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        temporary = Path(f.name)
        try:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    import argparse
    from .current import packaged_project

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--app-project", "--project", type=Path, required=True)
    parser.add_argument("--app-assembly", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with packaged_project():
        write_report(
            args.directory,
            json.loads(args.app_project.read_bytes()),
            json.loads(args.app_assembly.read_bytes()) if args.app_assembly else None,
            args.output,
        )
