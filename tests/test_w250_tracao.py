"""Controles da tração. Executar python -m unittest -v test_tracao em modelo."""

from itertools import product
import json
from math import sqrt
import unittest

from w250.modelo.tracao import avaliar, cone


IN = 25.4
KIP = 4.4482216152605
PSI = KIP / IN**2


def malha(sx=240, sy=370, forcas=(10.0, 10.0, 10.0, 10.0)):
    return [
        dict(haste=i + 1, x_mm=x * sx / 2, y_mm=y * sy / 2, T_kN=forcas[i])
        for i, (x, y) in enumerate(product((-1.0, 1.0), repeat=2))
    ]


def referencia(b, s, hef, fc, db, area, altura, tracao):
    """Exemplos nos sistemas originais, pol., psi, kip."""
    return avaliar(
        malha(s * IN, s * IN, (tracao * KIP / 4,) * 4),
        b * IN,
        b * IN,
        hef * IN,
        fc * PSI,
        db * IN,
        area * IN**2,
        altura * IN,
    )


class Tracao(unittest.TestCase):
    def test_dg1_4_7_3(self):
        # DG1 3ª ed. pp. 74–76. Fuste virtual amplo garante ausência de bordas.
        a = referencia(60, 4, 15, 4000, 0.875, 1.19, 25, 70)
        d = a["detalhes"]
        g = d["grupos"][0]
        self.assertAlmostEqual(g["ANc_mm2"] / IN**2, 49 * 49)
        self.assertAlmostEqual(g["ANco_mm2"] / IN**2, 9 * 15**2)
        self.assertAlmostEqual(g["Nb_kN"] / KIP, 92.3, delta=0.05)
        self.assertAlmostEqual(g["Ncb_kN"] / KIP, 109.0, delta=0.50)
        self.assertAlmostEqual(g["phi_Ncb_kN"] / KIP, 76.3, delta=0.35)
        self.assertAlmostEqual(d["phi_Np_kN"] / KIP, 26.7, delta=0.05)
        self.assertEqual(d["lateral"], [])
        self.assertLess(a["U"], 1.0)

    def test_dg1_4_7_15(self):
        d = referencia(20, 4, 14, 4000, 0.875, 1.19, 25, 70)["detalhes"]
        g = d["grupos"][0]
        self.assertAlmostEqual(g["hef_calc_mm"] / IN, 8.0 / 1.5)
        self.assertAlmostEqual(g["ANc_mm2"] / IN**2, 400.0)
        self.assertAlmostEqual(g["ANco_mm2"] / IN**2, 256.0)
        self.assertAlmostEqual(g["phi_Ncb_kN"] / KIP, 20.4, delta=0.05)
        self.assertGreater(g["U"], 3.0)

    def test_mnl17_E21(self):
        # Nominal. Publicação com armadura suplementar, ϕ=0,75 no cone e lateral.
        d = referencia(28, 16, 18, 4500, 1.25, 2.237, 45, 116)["detalhes"]
        g = d["grupos"][0]
        self.assertAlmostEqual(g["hef_calc_mm"] / IN, 16.0 / 3)
        self.assertAlmostEqual(g["ANc_mm2"] / IN**2, 784.0)
        self.assertAlmostEqual(g["psi_ed"], 0.925)
        self.assertAlmostEqual(g["Ncb_kN"] / KIP, 56.13, delta=0.05)
        self.assertAlmostEqual(d["Np_kN"] / KIP, 80.532)
        self.assertAlmostEqual(d["phi_Np_kN"] / KIP, 56.3724)
        linhas = [r for r in d["lateral"] if r["tipo"] == "linha"]
        self.assertEqual(len(linhas), 4)
        for r in linhas:
            self.assertAlmostEqual(r["Nsb0_kN"] / KIP, 96.319, delta=0.001)
            self.assertAlmostEqual(r["Nsb_kN"] / KIP, 139.100, delta=0.03)
        self.assertEqual(d["phi"], 0.70)

    def test_mnl17_E21_largura_maior(self):
        d = referencia(32, 16, 18, 4500, 1.25, 2.237, 45, 116)["detalhes"]
        g = d["grupos"][0]
        self.assertAlmostEqual(g["Ncb_kN"] / KIP, 79.256, delta=0.07)
        self.assertEqual(d["lateral"], [])
        self.assertGreaterEqual(d["cone_critico"]["U"], g["U"])

    def test_figura_R17_6_2_1_2_tres_bordas(self):
        # Duas hastes tracionadas a 5 pol. da esquerda e a 4 pol. da face inferior.
        pts = malha(9 * IN, 2 * IN, (10.0, 0.0, 10.0, 0.0))
        d = cone(pts, 36 * IN, 10 * IN, 5.5 * IN, 30, -8.5 * IN, 0)
        self.assertEqual(d["n_bordas"], 3)
        self.assertAlmostEqual(d["hef_calc_mm"] / IN, 4.0)
        self.assertAlmostEqual(d["ANc_mm2"] / IN**2, 200.0)
        self.assertAlmostEqual(d["psi_ec"], 1.0)

    def test_altura_real_e_reduzida(self):
        c = cone(malha(300, 300), 600, 600, 450, 25)
        self.assertAlmostEqual(c["hef_calc_mm"], 100.0)
        self.assertAlmostEqual(c["red_area"], 1.0)
        self.assertAlmostEqual(c["ANc_real_mm2"], 600**2)
        self.assertAlmostEqual(c["red_sobreposicao_real"], 1650**2 / (4.0 * 1350**2))
        self.assertAlmostEqual(c["red_bordas_real"], 600**2 / 1650**2)
        self.assertLess(c["fracao_isoladas"], 0.2)
        self.assertEqual(c["kc_US"], 24.0)

    def test_duas_excentricidades(self):
        pts = malha(200, 300, (1.0, 2.0, 3.0, 4.0))
        a = cone(pts, 2000, 2000, 200, 30)
        self.assertAlmostEqual(a["eNx_mm"], 40.0)
        self.assertAlmostEqual(a["eNy_mm"], 30.0)
        self.assertAlmostEqual(a["psi_ec"], 300**2 / (340 * 330))
        self.assertAlmostEqual(a["red_sobreposicao"], 800 * 900 / (4 * 600**2))
        self.assertAlmostEqual(a["red_bordas"], 1.0)
        self.assertAlmostEqual(a["fracao_isoladas"], a["psi_ec"] * a["red_area"])

    def test_grupos_separados(self):
        for sx, sy, n in [(300.0, 300.0, 4), (300.0, 299.0, 2), (299.0, 299.0, 1)]:
            d = avaliar(malha(sx, sy), 1000, 1000, 100, 30, 31.75, 1400, 500)[
                "detalhes"
            ]
            self.assertEqual(len(d["grupos"]), n)
            self.assertEqual(sum(g["n"] for g in d["grupos"]), 4)

    def test_projecao_em_L_e_diagonal(self):
        forcas = [(1.0, 1.0, 1.0, 0.0), (1.0, 0.0, -2.0, 1.0)]
        for fs, A in zip(forcas, [500**2 - 200**2, 2 * 300**2 - 100**2]):
            a = cone(malha(200, 200, fs), 1000.0, 1000.0, 100.0, 25.0)
            self.assertAlmostEqual(a["ANc_mm2"], A)
            self.assertEqual(a["T_kN"], sum(max(t, 0) for t in fs))
            self.assertEqual(a["n"], sum(t > 0 for t in fs))

    def test_sem_tracao_e_uma_haste(self):
        d = avaliar(
            malha(forcas=(-2.0, 0.0, 0.0, 0.0)), 700, 800, 350, 25, 38.1, 2010, 600
        )
        self.assertEqual(d["U"], 0.0)
        self.assertIsNone(d["detalhes"]["cone_critico"])
        json.dumps(d, allow_nan=False)
        a = avaliar(
            malha(forcas=(10.0, 0.0, 0.0, 0.0)), 480, 610, 350, 25, 38.1, 2010, 600
        )
        g = a["detalhes"]["grupos"][0]
        self.assertEqual(g["n"], 1)
        self.assertAlmostEqual(g["psi_ec"], 1.0)
        self.assertAlmostEqual(a["detalhes"]["lateral"][0]["fator"], 0.5)

    def test_cobertura_e_dominio(self):
        a = avaliar(malha(), 400, 540, 350, 75, 38.1, 2010, 440)
        self.assertAlmostEqual(a["detalhes"]["fc_MPa"], 10000 * PSI)
        self.assertAlmostEqual(
            a["detalhes"]["cobrimento_inferior_mm"], 90 - 10 - 1.505 * IN
        )
        self.assertAlmostEqual(
            a["detalhes"]["cobrimento_lateral_mm"], 80 - 2.742 * IN / 2
        )
        self.assertTrue(any("lateral" in s for s in a["pendencias"]))
        self.assertTrue(any("Altura" in s for s in a["pendencias"]))
        b = avaliar(malha(100, 200), 800, 900, 350, 25, 38.1, 2010, 600)
        self.assertTrue(any("4db" in s for s in b["pendencias"]))

    def test_efeito_da_borda_sem_perda_de_h(self):
        pts = malha(300, 300, (1.0, 2.0, 3.0, 4.0))
        r = cone(pts, 1500, 1500, 200, 25, 450, 0)
        self.assertAlmostEqual(r["red_bordas"], 750 / 900)
        self.assertAlmostEqual(r["psi_ed"], 0.85)
        self.assertAlmostEqual(r["red_area"], r["red_sobreposicao"] * r["red_bordas"])
        self.assertEqual(r["ca_mm"]["+X"], 150)
        self.assertAlmostEqual(r["hef_calc_mm"], 200.0)

    def test_espelho(self):
        a = avaliar(
            malha(forcas=(10, 4, 0, 2)), 800, 600, 380, 25, 31.75, 1400, 650, 45, -10
        )
        b = avaliar(
            malha(forcas=(0, 2, 10, 4)), 800, 600, 380, 25, 31.75, 1400, 650, -45, -10
        )
        for m in a["modos"]:
            self.assertAlmostEqual(a["modos"][m], b["modos"][m])

    def test_intervalos_das_equacoes(self):
        for h, k in [(10.0, 24), (11.0, 16), (25.0, 16), (26.0, 24)]:
            c = cone(malha(), 4000, 4000, h * IN, 25)
            self.assertEqual(c["kc_US"], k)
            self.assertAlmostEqual(
                c["Nb_kN"],
                KIP * k * sqrt(25 / PSI) * h ** (1.5 if k == 24 else 5 / 3) / 1000,
            )

    def test_invalidos(self):
        for pts in [
            malha(0),
            malha()[:3],
            malha(600),
            malha(1000),
            malha(forcas=(float("nan"), 0, 0, 0)),
        ]:
            with self.assertRaises(ValueError):
                avaliar(pts, 600, 800, 350, 25, 38.1, 2010, 600)
        for a in [0, -1, float("nan")]:
            with self.assertRaises(ValueError):
                avaliar(malha(), 600, 800, 350, 25, 38.1, a, 600)
        with self.assertRaises(ValueError):
            avaliar(malha(), 600, 800, 600, 25, 38.1, 2010, 600)


if __name__ == "__main__":
    unittest.main()
