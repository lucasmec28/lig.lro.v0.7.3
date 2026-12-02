"""Plot the fixed E-boundary convergence study and the physical NA2 unit-length demands."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np


def plot(source, destination):
    data = json.loads(source.read_text())
    local = data["local_models"]
    uniform = [
        (h, f"patchE_5_{h}_PARDISO") for h in ("1.25", "0.85", "0.65", "0.45", "0.36")
    ]
    uniform.append(("0.28", "patchE_5_0.28_pcg"))
    edge = [(h, "patchE_5_top_" + h) for h in ("0.25", "0.16", "0.10", "0.065")]
    edge.append(("0.042", "patchE_5_top_0.042_m9"))
    fig, (section, weld) = plt.subplots(1, 2, figsize=(11.4, 4.7), layout="constrained")
    for ax in (section, weld):
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", color="#d6dde3", linewidth=0.7)
        ax.set_axisbelow(True)
    for pairs, color, description in (
        (uniform, "#355b81", "Espessura inteira"),
        (edge, "#a65727", "Aresta superior"),
    ):
        for side, style, label in (
            ("minus", "o-", "lado −"),
            ("plus", "s--", "lado +"),
        ):
            available = [
                (float(h), local[key]["values"]["weak_Mnn_Mnt"][side][1])
                for h, key in pairs
                if key in local
            ]
            x, y = zip(*available)
            section.plot(
                x,
                y,
                style,
                markersize=4,
                color=color,
                label=description + " · " + label,
            )
    section.set_xscale("log")
    section.set_xticks([1.25, 0.65, 0.36, 0.16, 0.065, 0.042])
    section.xaxis.set_major_formatter(
        FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
    )
    section.invert_xaxis()
    section.minorticks_off()
    section.set_xlabel("Tamanho-alvo da malha (mm)")
    section.set_ylabel("Momento torsor (N·mm/mm)")
    section.set_title("Janela 5 da placa", loc="left", fontweight="bold")
    section.legend(frameon=False, fontsize=8.6)
    key = "W_NA2_P/mesa"
    tip = data["whole_vertical_fillet"]["tipNA2_0.16"]
    rows = tip["critical_throat_profile"]["minus"]
    bounds = np.array([row[0] for row in rows])
    edges = np.r_[bounds[:, 0], bounds[-1, 1]]
    stress = np.array([row[1] for row in rows]) / (6 / np.sqrt(2))
    avg = tip["throats"][key]["minus"]["whole_mean_MPa"]
    weld.stairs(
        stress,
        edges,
        baseline=None,
        label="Média de cada trecho de 1 mm",
        color="#355b81",
        linewidth=2,
    )
    weld.axhline(
        avg,
        color="#a65727",
        linestyle="--",
        label=f"Média do cordão ({avg:.1f} MPa)".replace(".", ","),
    )
    weld.annotate(
        f"{stress[-1]:.1f} MPa".replace(".", ","),
        xy=(edges[-1] - 0.5, stress[-1]),
        xytext=(-7, 9),
        textcoords="offset points",
        ha="right",
        color="#224665",
        weight="bold",
    )
    weld.set(
        xlabel="Altura a partir da placa (mm)",
        ylabel="Tensão média resultante na garganta (MPa)",
        xlim=(0, 40.5),
        ylim=(0, max(stress) * 1.20),
    )
    weld.set_title("Filete vertical da nervura NA2", loc="left", fontweight="bold")
    weld.legend(frameon=False, fontsize=8.6, loc="upper left")
    fig.suptitle(
        "Base com seis nervuras · contorno do modelo E", fontweight="bold", fontsize=14
    )
    plt.rcParams["svg.hashsalt"] = "lig-lro-r11"
    plt.rcParams["svg.fonttype"] = "none"
    fig.savefig(destination, metadata={"Date": None})
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    plot(a.source, a.destination)
