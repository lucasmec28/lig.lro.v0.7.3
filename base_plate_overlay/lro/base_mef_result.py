"""Portable numerical review for the loaded fixed-base project."""

from hashlib import sha256
import json
import math
import re

SCHEMA = "lro.base_fixed_mef_result.v1"
COLUMNS = ("Componente", "Grandeza", "Valor", "Unidade")
HEX = re.compile(r"[0-9a-f]{64}")


def project_digest(project):
    if "input" in project and "assembly" in project:
        local = project["input"]
        connection = dict(
            base=local["base"]["connection"],
            local=local["local"],
            type=local["connection_type"],
            schema=local["schema"],
            assembly=project["assembly"],
        )
    else:
        connection = project["connection"]
    payload = json.dumps(
        connection,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return sha256(payload.encode()).hexdigest()


def read_for_project(raw, project):
    """Treat a file as a reported calculation, never a design check or a signed result."""
    try:
        data = json.loads(raw)
        if data["schema"] != SCHEMA or data["qualified_for_design"] is not False:
            raise ValueError("Formato de resultado numérico não reconhecido.")
        if data["project_sha256"] != project_digest(project):
            raise ValueError("Os dados deste cálculo diferem do projeto aberto.")
        if not all(
            isinstance(data[k], str) and HEX.fullmatch(data[k])
            for k in ("model_sha256", "input_sha256", "frd_sha256")
        ):
            raise ValueError(
                "O arquivo não identifica a malha, o cálculo e o campo de deslocamentos."
            )
        for key in ("rows", "assembly"):
            records = data[key]
            if not isinstance(records, list) or not 1 <= len(records) <= 1000:
                raise ValueError("Tabela numérica ausente ou inválida.")
            for row in records:
                if (
                    not isinstance(row, list)
                    or len(row) != 4
                    or not all(
                        isinstance(row[i], str) and 0 < len(row[i]) <= 160
                        for i in (0, 1, 3)
                    )
                    or type(row[2]) not in (int, float)
                    or not math.isfinite(row[2])
                ):
                    raise ValueError("Valor de componente ou unidade inválida.")
        notes = data.get("limitations", [])
        reference = data.get("hardware_reference", "")
        if (
            not isinstance(notes, list)
            or len(notes) > 30
            or not all(isinstance(s, str) and 0 < len(s) <= 2000 for s in notes)
            or not isinstance(reference, str)
            or len(reference) > 10000
        ):
            raise ValueError("As observações da montagem são inválidas.")
        return data
    except (
        KeyError,
        TypeError,
        UnicodeError,
        json.JSONDecodeError,
        OverflowError,
    ) as exc:
        raise ValueError("Arquivo de resultado numérico inválido.") from exc


def render_result(project, key):
    import streamlit as st

    with st.expander("Resultado em elementos finitos do projeto"):
        packet = st.file_uploader(
            "Carregar resultado numérico da base (.json)", type=["json"], key=key
        )
        if packet is not None:
            try:
                numeric = read_for_project(packet.getvalue(), project)
            except ValueError as exc:
                st.warning(str(exc))
            else:
                st.caption(
                    "Uma combinação e uma malha global. Os índices correspondem aos componentes indicados. A segunda tabela identifica a montagem usada no modelo."
                )
                for table in ("rows", "assembly"):
                    st.dataframe(
                        [dict(zip(COLUMNS, row)) for row in numeric[table]],
                        hide_index=True,
                        use_container_width=True,
                    )
                if numeric.get("hardware_reference"):
                    st.text(numeric["hardware_reference"])
                for note in numeric.get("limitations", []):
                    st.text(note)
                st.caption("Campo de deslocamentos SHA-256 " + numeric["frd_sha256"])
