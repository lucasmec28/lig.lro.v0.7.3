"""R17 | Triagem estática de filetes em gargantas retangulares independentes.

O MEF fornece forças e momentos no centro de cada garganta, em kN e kN.mm.
A lei resistente isotrópica se refere ao metal da solda. A redistribuição
é uma hipótese de análise, sem crédito por contato ou por fator direcional.
"""
from functools import lru_cache
import math
import numpy as np
from scipy.linalg import null_space
from scipy.optimize import minimize

TAU_MPA = 0.60 * 485.0 / 1.35
NOMES = ("ExtS", "IntSD", "IntSE", "AlmaE", "ExtN", "IntND", "IntNE", "AlmaD")
EPS = 1e-9


def _exigir(condicao, msg):
    if not condicao:
        raise ValueError("R17 • " + msg)


def _operador(u, v, r):
    """Adjunto das resultantes normalizadas, u longitudinal, v transversal."""
    g = np.zeros((len(u), 3, 6))
    g[:, :, :3] = np.eye(3)
    g[:, 2, 3] = 2 * v
    g[:, 2, 4] = -2 * u
    g[:, 0, 5] = -2 * v * r
    g[:, 1, 5] = 2 * u
    return g


@lru_cache(maxsize=40)
def _grade(n, r):
    def montar(e):
        u, v = np.meshgrid(e, e)
        return _operador(u.ravel(), v.ravel(), r)
    arestas = np.linspace(-1, 1, n + 1)
    g = montar((arestas[1:] + arestas[:-1]) / 2)
    pesos = np.ones(n + 1) / n
    pesos[[0, -1]] *= .5
    return (g, montar(arestas), np.outer(pesos, pesos).ravel(),
            1 / np.square(g).sum(axis=1).mean(axis=0))


def _vel(g, y):
    # einsum evita iniciar uma equipe BLAS para cada operação de seis colunas.
    return np.einsum("ijk,k->ij", g, y)


def _resultantes(g, t):
    return np.einsum("ijk,ij->k", g, t) / len(g)


def campo(b, r, n=24):
    """Limites estáticos, testemunha e pico afim para uma seção a/L = r.

    b = [F, 4M1/a, 4M2/L, 4M3/L] / (qRd L), em eixos locais.
    Cada subárea tem tensão uniforme, o que integra força e momento
    exatamente. A prova usa o campo corrigido, independente de convergência
    ótima do BFGS. Os nós da quadratura superior são diferentes dos centros.
    """
    b = np.asarray(b, dtype=float)
    _exigir(b.shape == (6,) and np.isfinite(b).all() and np.isfinite(r) and r > 0
            and isinstance(n, int) and 4 <= n <= 128 and n % 2 == 0, "Dados de garganta inválidos.")
    g, vertices, w, inv = _grade(n, float(r))
    norma = np.linalg.norm(b)
    if norma == 0:
        return 0., 0., np.zeros((n, n, 3)), 0.
    z = b / norma
    Z = null_space(z[None, :])
    def funcao(x):
        u = _vel(g, z + Z @ x)
        h = np.sqrt(np.einsum("ij,ij->i", u, u) + (0.002/n)**2)
        return h.mean(), Z.T @ _resultantes(g, u / h[:, None])
    opt = minimize(funcao, np.zeros(5), jac=True, method="BFGS",
                   options={"gtol": 1e-9, "maxiter": 55})
    y = z + Z @ opt.x
    _exigir(np.isfinite(y).all(), "Não foi possível obter o campo virtual.")
    # Por convexidade da norma, trapézios majoram o denominador do trabalho virtual.
    den = w @ np.linalg.norm(_vel(vertices, y), axis=1)
    inf = max(np.linalg.norm(b[:3]), abs(b @ y) / den)
    u = _vel(g, y)
    h = np.sqrt(np.einsum("ij,ij->i", u, u) + (0.002/n)**2)
    t = (b @ y / h.mean()) * u / h[:, None]
    # A média de g.T g é diagonal no sistema local centrado.
    t += _vel(g, inv * (b - _resultantes(g, t)))
    sup = np.linalg.norm(t, axis=1).max()
    afim = np.linalg.norm(_vel(vertices, b * [1, 1, 1, .75, .75, .75/(1+r*r)]), axis=1).max()
    _exigir(np.isfinite([inf,sup,afim]).all() and inf <= min(sup,afim) + 1.e-9*max(norma,1)
            and np.linalg.norm(b - _resultantes(g, t)) < 1e-10*max(norma,1),
            "Falha de equilíbrio no campo de tensões.")
    return float(inf), float(sup), t.reshape(n, n, 3), float(afim)


def geometria(nome, perna, recuo, t):
    """Reconstrói o centro físico da seção da malha W e a base ortonormal."""
    _exigir(nome in NOMES, "Cordão desconhecido.")
    fim = 74. - recuo
    if nome.startswith("Alma"):
        lado = 1 if nome == "AlmaD" else -1
        raiz = np.array([3.8 * lado, 0., t/2])
        e = np.array([0., 1., 0.])
        d = np.array([lado, 0., 1.])
        L = 218.
    else:
        lado = 1 if nome[3] == "N" else -1
        ext = nome.startswith("Ext")
        x = 0. if ext else (fim + 14.8) / 2 * (1 if nome[-1] == "D" else -1)
        raiz = np.array([x, (133 if ext else 120) * lado, t/2])
        e = np.array([1., 0., 0.])
        d = np.array([0., lado if ext else -lado, 1.])
        L = 2 * fim if ext else fim - 14.8
    v = d / math.sqrt(2.)
    return raiz + d * perna / 4., np.array([e, v, np.cross(e, v)]), L


def _cordao(c, r, n):
    nome, d = c["cordao"], c["perna"]
    O, R, L = geometria(nome, d, r["recuo"], r["t"])
    _exigir(d == (6 if nome.startswith("Alma") else r["d"]) and d in (6, 8, 10)
            and L >= max(40, 4*d) and abs(c["compr_mm"]-L)<1e-6, "Comprimento ou perna incompatível.")
    a = d / math.sqrt(2.)
    qrd = a * TAU_MPA / 1000.
    _exigir(abs(c["garganta"]-a)<1e-7 and abs(qrd-c["qrd_kN_mm"])<1e-8,
            "Garganta ou resistência incompatível com o filete E70.")
    F = np.array([c["F"+k+"_kN"] for k in "xyz"])
    M = np.array([c["M"+k+"_kNmm"] for k in "xyz"])
    b = np.r_[R @ F, (R @ M) * 4. / [a,L,L]] / (qrd*L)
    inf, sup, T, afim = campo(b, a/L, n)
    if inf <= 1+EPS and sup >= 1-EPS and n < 64:
        n *= 2
        inf, sup, T, afim = campo(b, a/L, n)
    # Segunda integração no sistema físico, sem usar o operador adimensional.
    f = (T @ R) * (qrd * L / n**2)
    x = (np.arange(n)+.5)/n-.5
    braco = (x[None,:,None] * L * R[0] + x[:,None,None] * a * R[1])
    F1 = f.sum(axis=(0,1))
    M1 = np.cross(braco, f).sum(axis=(0,1))
    ef, em = np.linalg.norm(F1-F), np.linalg.norm(M1-M)
    _exigir(ef < 1.e-7 and em < 1.e-5, "Força ou momento alterado no cordão " + nome + ".")
    q = f.sum(axis=0) / (L/n)
    qs = np.linalg.norm(q, axis=1)
    _exigir(max(qs) <= (sup+EPS)*qrd, "Força linear acima do limite do campo.")
    return dict(cordao=nome, Uinf=inf, Usup=sup, Uafim=afim,
                Ulinha=float(max(qs)/qrd), qSd=float(max(qs)), qRd=qrd,
                n=n, L_mm=L, Uq_el=float(c["Uq"]), Ulocal_el=float(c["Utracao"]),
                erroF_kN=float(ef), erroM_kNmm=float(em),
                q_xyz_kN_mm=q.tolist(), pico_por_faixa=np.linalg.norm(T,axis=2).max(axis=0).tolist()
                ), F1, M1 + np.cross(O, F1)


def avaliar(obj, n=24):
    """Somente para transmissão integral pelas oito soldas do modelo W 250."""
    r = obj["resumo"]
    _exigir(r.get("perfil") is None,
            "O estudo histórico de redistribuição não se aplica às seções parametrizadas.")
    _exigir(not r["ct"] and abs(r.get("Cw", 0.)) <= 1.e-9,
            "O caso de contato direto não admite redistribuição pela R17.")
    _exigir(r["errF"] < .1 and r["errM"] < 20 and r["residuo"] < 1.e-7,
            "MEF sem equilíbrio verificado.")
    _exigir(sorted(c["cordao"] for c in obj["cordoes"]) == sorted(NOMES),
            "São necessários oito cordões independentes.")
    for k, chave in (("Uq", "Uq"), ("Utr", "Utracao")):
        v = [c[chave] for c in obj["cordoes"]]
        _exigir(all(math.isfinite(x) and x >= 0 for x in v)
                and abs(r[k]-max(v)) < 1.e-7, "Inconsistência no pico elástico.")
    F = np.zeros(3)
    M = np.zeros(3)
    cs = []
    for x in obj["cordoes"]:
        c, f, m = _cordao(x, r, n)
        cs.append(c)
        F += f
        M += m
    ef = np.linalg.norm(F-[r["Vx"],r["Vy"],-r["N"]])*1000
    em = np.linalg.norm(M+np.array([r["Mx"],r["My"],0.])*1000)*1000
    _exigir(ef < .1 and em < 20., "O conjunto dos filetes não recupera as ações no plano médio.")
    controle = max(cs, key=lambda c:c["Usup"])
    valores = {k:max(c[k] for c in cs) for k in ("Uinf","Usup","Ulinha","Uafim")}
    if valores["Uinf"] > 1 + EPS:
        estado = "insuficiente"
        msg = "A resistência é insuficiente mesmo com redistribuição dentro de cada cordão. Rever a ligação."
    elif valores["Usup"] >= 1 - EPS:
        estado = "indeterminado"
        msg = "A faixa de cálculo alcança o limite resistente. Sem margem demonstrada, revisar o caso."
    elif r["Uq"] >= 1 - EPS:
        estado = "condicionado"
        msg = ("O índice elástico por comprimento atinge ou supera 1. O campo estático só pode ser "
               "admitido após comprovar compatibilidade e capacidade de deformação.")
    elif r["Utr"] >= 1 - EPS:
        estado = "condicionado"
        msg = ("A força por comprimento fica abaixo da resistência sem redistribuição. "
               "O pico local na garganta exige revisão de compatibilidade e do metal-base.")
    else:
        estado = "sem_excesso"
        msg = ("Os filetes ficam abaixo da referência elástica sem depender da redistribuição. "
               "Conferir metal-base e execução.")
    leitura = estado
    if estado == "condicionado":
        leitura = "requer_redistribuicao" if r["Uq"] >= 1 - EPS else "pico_local"
    return dict(versao="R19", leitura=leitura, metodo="Equilíbrio independente de seis componentes por cordão",
                automatico=False, estado=estado, mensagem=msg, tau_Rd_MPa=TAU_MPA,
                cordao=controle["cordao"], erroF_N=float(ef), erroM_Nmm=float(em),
                cordoes=cs, **valores)


def incorporar(obj):
    """Conserva os vetores originais, inclusive na campanha histórica."""
    return dict(obj, redistribuicao=avaliar(obj))
