"""Verificações de 17.7.2 e 17.7.3. Fontes e alcance em ../Corte.md."""

import json
import math
import unittest
from itertools import product
from w250.modelo.corte import IN, KIP, PSI, _borda, avaliar


def grupo(sx, sy, vx, vy):
    return [
        dict(
            x_mm=i * sx / 2,
            y_mm=j * sy / 2,
            T_kN=0.0,
            Vx_kN=vx / 4,
            Vy_kN=vy / 4,
            haste=k,
        )
        for k, (i, j) in enumerate(product((-1, 1), repeat=2), 1)
    ]


def rodar(g, bx=560.0, by=720.0, hef=320.0, fck=25.0, db=32.0, h=600.0, ex=0.0, ey=0.0):
    return avaliar(g, bx, by, hef, fck, db, 1000.0, h, ex, ey)


class Controles(unittest.TestCase):
    def test_skyciv_5_6_7(self):
        g = grupo(8 * IN, 8 * IN, 3 * KIP, KIP)
        ret = rodar(g, 13 * IN, 13 * IN, 5 * IN, 3000 * PSI, 0.5 * IN, 8 * IN)
        d = ret["detalhes"]

        def frente(face):
            return next(
                p
                for p in d["bordas"]
                if p["face"] == face
                and p["caso"] == "frente_real"
                and p["direcao"] == "+X"
            )

        f = frente("+X")
        self.assertEqual(len(f["hastes"]), 1)
        self.assertAlmostEqual(f["Vsd_kN"] / KIP, 0.75)
        self.assertAlmostEqual(f["Avco_mm2"] / IN**2, 28.125)
        self.assertAlmostEqual(f["Avc_mm2"] / IN**2, 23.4375)
        self.assertAlmostEqual(f["le_mm"] / IN, 4.0)
        self.assertAlmostEqual(f["Vb_a_kN"] / KIP, 1.6243, 4)
        self.assertAlmostEqual(f["Vb_b_kN"] / KIP, 1.9486, 4)
        # O relatório público adota 0,65. Conferir suas contas separadamente.
        self.assertAlmostEqual(0.65 * f["Vcb_kN"] / KIP, 0.79186, 5)
        self.assertAlmostEqual(0.65 * frente("+Y")["Vcb_kN"] / KIP, 1.7597, 4)
        self.assertAlmostEqual(0.75 * KIP / (0.65 * f["Vcb_kN"]), 0.94714, 5)
        q = next(a for a in d["pryout"] if len(a["hastes"]) == 4)
        self.assertAlmostEqual(q["Ncp_kN"] / KIP, 13.415, 3)
        self.assertAlmostEqual(0.65 * q["Vcp_kN"] / KIP, 17.44, 2)
        self.assertAlmostEqual(q["cone"]["ANc_mm2"] / IN**2, 169.0)
        self.assertAlmostEqual(q["cone"]["ANco_mm2"] / IN**2, 64.0)
        self.assertAlmostEqual(q["Vsd_kN"] / KIP, math.sqrt(10))
        # A R11 adicionalmente testa o fundo levando o corte integral.
        self.assertAlmostEqual(q["phi"], 0.70)
        self.assertEqual(d["borda_critica"]["caso"], "fundo_total")
        self.assertAlmostEqual(ret["U"], 1.31297467, 7)

    def test_aci_figura_R17_7_2_1_2(self):
        # Seção estreita com duas bordas e altura limitando a superfície.
        r = _borda(
            12 * IN,
            21 * IN,
            8 * IN,
            5 * IN,
            3000 * PSI,
            0.5 * IN,
            [(1, -3.5 * IN, 1.0), (2, 5.5 * IN, 1.0)],
        )
        self.assertAlmostEqual(r["ca1_mm"] / IN, 8 / 1.5)
        self.assertAlmostEqual(r["Avc_mm2"] / IN**2, 168.0)
        self.assertAlmostEqual(r["Avco_mm2"] / IN**2, 128.0)
        self.assertAlmostEqual(r["psi_h"], 1.0)
        self.assertAlmostEqual(r["psi_ed"], 0.8875)  # equação 17.7.2.4.1b

    def test_manual_aci_mnl17_e21(self):
        g = grupo(16 * IN, 16 * IN, 100.0, 0.0)
        d = rodar(g, 32 * IN, 32 * IN, 18 * IN, 4500 * PSI, 1.25 * IN, 40 * IN)[
            "detalhes"
        ]
        for caso, c, av, av0, vb in (
            ("frente_metade", 8, 384, 288, 13644),
            ("fundo_total", 24, 1152, 2592, 70898),
        ):
            f = next(
                x
                for x in d["bordas"]
                if x["face"] == "+X" and x["caso"] == caso and len(x["hastes"]) == 2
            )
            self.assertAlmostEqual(f["ca1_mm"] / IN, c)
            self.assertAlmostEqual(f["Avc_mm2"] / IN**2, av)
            self.assertAlmostEqual(f["Avco_mm2"] / IN**2, av0)
            self.assertAlmostEqual(f["Vsd_kN"], 50.0 if c == 8 else 100.0)
            self.assertLess(abs(f["Vb_kN"] * 1000 / KIP / vb - 1), 0.0013)
            if c == 8:
                # Manual com armadura. Aplicar só no controle externo.
                self.assertAlmostEqual(f["psi_ed"], 0.90)
                self.assertLess(abs(f["Vcb_kN"] * 0.75 * 1.2 / KIP / 14.7 - 1), 0.004)

    def test_sobreposicao_e_excentricidade(self):
        a, b = (1, -40.0, 3.0), (2, 40.0, 1.0)
        r = _borda(100.0, 700.0, 125.0, 80.0, 25.0, 16.0, [a, b])
        self.assertAlmostEqual(r["ev_mm"], 20.0)
        self.assertAlmostEqual(r["psi_ec"], 1 / (1 + 20 / 150))
        self.assertAlmostEqual(r["psi_h"], math.sqrt(150 / 125))
        self.assertAlmostEqual(r["Avc_mm2"], 380 * 125.0)
        self.assertAlmostEqual(r["Avco_mm2"], 300 * 150.0)
        self.assertLess(r["Avc_mm2"], 2 * r["Avco_mm2"])

    def test_reversao_e_rotacao(self):
        g = grupo(240.0, 370.0, 12.0, -16.0)
        g[1]["Vx_kN"] = 2.1
        g[2]["Vy_kN"] = -2.7
        b = rodar(g, ex=30.0, ey=-20.0)
        g2 = [
            dict(x_mm=-p["y_mm"], y_mm=p["x_mm"], Vx_kN=-p["Vy_kN"], Vy_kN=p["Vx_kN"])
            for p in g
        ]
        c = rodar(g2[::-1], 720.0, 560.0, ex=20.0, ey=30.0)
        for k in b["modos"]:
            self.assertAlmostEqual(b["modos"][k], c["modos"][k])
        self.assertGreater(
            rodar(grupo(240.0, 370.0, 16.0, 0.0), ex=100.0)["U"],
            rodar(grupo(240.0, 370.0, -16.0, 0.0), ex=100.0)["U"],
        )
        json.dumps(b, allow_nan=False)

    def test_mesma_linha_oposicao_e_ausencia(self):
        g = grupo(240.0, 370.0, 0.0, 0.0)
        b = rodar(g)
        self.assertEqual(b["U"], 0.0)
        self.assertIsNone(b["detalhes"]["borda_critica"])
        g[0]["Vx_kN"] = 2.0
        g[1]["Vx_kN"] = -2.0
        b = rodar(g)
        d = b["detalhes"]
        self.assertGreater(b["U"], 0.0)
        self.assertTrue(all(len(p["hastes"]) == 1 for p in d["bordas"]))
        self.assertAlmostEqual(max(p["Vsd_kN"] for p in d["pryout"]), 4.0)
        self.assertTrue(all(p["hastes"] == p["cone"]["hastes"] for p in d["pryout"]))

    def test_espacamento_menor_que_borda(self):
        r = rodar(grupo(180.0, 240.0, 10.0, 0.0), 800.0, 720.0)
        frente = [p for p in r["detalhes"]["bordas"] if p["face"] == "+X"]
        self.assertTrue(
            any(p["caso"] == "frente_total" and p["Vsd_kN"] == 10.0 for p in frente)
        )
        self.assertFalse(any(p["caso"] == "frente_metade" for p in frente))

    def test_kcp_limites_e_dominio(self):
        g = grupo(240.0, 370.0, 12.0, -16.0)
        for z, k in [(63.4, 1.0), (63.5, 2.0)]:
            r = rodar(g, hef=z)
            self.assertEqual(r["detalhes"]["pryout_critico"]["kcp"], k)
            self.assertEqual(len(r["detalhes"]["pryout"]), 4)
        self.assertAlmostEqual(rodar(g, fck=80.0)["U"], rodar(g, fck=10000 * PSI)["U"])
        self.assertTrue(rodar(g, db=65.0)["pendencias"])
        for q in (dict(h=300.0), dict(ex=200.0), dict(fck=-1.0), dict(bx=math.nan)):
            with self.assertRaises(ValueError):
                rodar(g, **q)
        with self.assertRaises(ValueError):
            rodar(g[:-1])


if __name__ == "__main__":
    unittest.main()
