"""Metal-base junto à ligação entre perfil I/H e placa.

Usa a malha e a solução convergida. Unidades internas N, mm e MPa.
As comparações seccionais NÃO constituem aprovação da ligação.
Ver ../METAL_BASE.md para hipóteses, limites e reprodução.
"""
from dataclasses import asdict, dataclass
from math import isfinite
import numpy as np
from numpy.linalg import norm

_EX, _EY, _EZ = np.eye(3)
_TOL = 1.e-6


def _exigir(teste, mensagem):
    if not teste:
        raise ValueError(mensagem)


@dataclass(frozen=True)
class Material:
    fy: float
    fu: float
    ga1: float = 1.10
    ga2: float = 1.35

    def __post_init__(self):
        _exigir(all(isfinite(a) and a > 0 for a in asdict(self).values()) and self.fu >= self.fy,
                "Verificar fy, fu e coeficientes do material.")


PERFIL = Material(345., 450.)
CHAPA = Material(250., 400.)


def resistencias(aco, ag, an, anv, ct, lc_r=None):
    """NBR 8800:2024, 6.5.3 a 6.5.5. Áreas em mm², resistências em N.

    Não calcula estabilidade. Sem esbeltez válida a resistência à
    compressão permanece nula no JSON (None, indeterminada, não zero).
    """
    _exigir(isfinite(ag) and 0 < an <= ag and 0 < anv <= ag and 0 < ct <= 1,
            "Área líquida, área bruta ou Ct inválido.")
    _exigir(lc_r is None or (isfinite(lc_r) and lc_r >= 0), "Esbeltez inválida.")
    ny = aco.fy * ag / aco.ga1
    ntu = aco.fu * ct * an / aco.ga2
    vy = .6 * ny
    vu = .6 * aco.fu * anv / aco.ga2
    return dict(Ny=ny, Ntu=ntu, NtRd=min(ny, ntu), Vy=vy, Vu=vu, VRd=min(vy, vu),
                NcRd=ny if lc_r is not None and lc_r < 25 else None,
                compressao="pendente_Lc_r" if lc_r is None else
                ("6.5.4a" if lc_r < 25 else "pendente_5.3"))


def rasgamento(aco, agv, anv, ant, cts):
    """6.5.6, em N. Exige mecanismo previamente identificado pelo projetista."""
    _exigir(isfinite(agv) and 0 < anv <= agv and isfinite(ant) and ant > 0 and cts in (.5, 1.),
            "Conferir áreas das trajetórias e Cts.")
    return (.6 * min(aco.fu * anv, aco.fy * agv) + cts * aco.fu * ant) / aco.ga2


def _geometria(vertices, n):
    """Área, centro e matriz integral de [u,v]⊗[u,v] de polígonos sem sobreposição."""
    u = _EY if abs(n[0]) > .9 else _EX
    uv = np.column_stack([u, np.cross(n, u)])  # u × v = n
    p = np.asarray(vertices)
    _exigir(np.ptp(p @ n) < _TOL, "Seção não plana.")
    x, y = np.moveaxis(p @ uv, -1, 0)
    X, Y = np.roll(x, -1, axis=1), np.roll(y, -1, axis=1)
    d = x * Y - y * X
    d *= np.sign(d.sum(1))[:, None]
    a = d.sum() / 2
    _exigir(a > _TOL and np.all(d.sum(1) > 0), "Polígono degenerado.")
    g = np.array([((x + X)*d).sum(), ((y + Y)*d).sum()]) / (6*a)
    j11 = ((x*x + x*X + X*X)*d).sum()/12
    j22 = ((y*y + y*Y + Y*Y)*d).sum()/12
    j12 = ((2*x*y + x*Y + X*y + 2*X*Y)*d).sum()/24
    j = np.array([[j11, j12], [j12, j22]]) - a * np.outer(g, g)
    _exigir(np.linalg.eigvalsh(j).min() > 0, "Inércia da seção não positiva.")
    return a, uv @ g + n*(p[0, 0] @ n), uv, j


def _secao(nome, grupo, aco, n, vertices, pos, forcas):
    """Resultantes completas e distribuição normal afim equivalente em área."""
    a, c, uv, j = _geometria(vertices, n)
    r, f = pos.reshape(-1, 3) - c, forcas.reshape(-1, 3)
    _exigir(r.shape == f.shape and np.ptp(r @ n) < _TOL and abs(r[0] @ n) < _TOL,
            "Solicitações fora da seção.")
    F = f.sum(0)
    M = np.cross(r, f).sum(0)
    N = F @ n
    V = norm(F - N*n)
    mu, mv = M @ uv
    grad = np.linalg.solve(j, [-mv, mu])
    sig = N/a + ((vertices - c) @ uv) @ grad
    ref = resistencias(aco, a, a, a, 1.)
    ct_ref = grupo != "W"
    return dict(secao=nome, grupo=grupo, normal=n.tolist(), centro_mm=c.tolist(),
                area_mm2=float(a), r_min_mm=float(np.sqrt(np.linalg.eigvalsh(j)[0]/a)),
                F_kN=(F/1000).tolist(), M_centro_kNm=(M/1e6).tolist(),
                N_kN=float(N/1000), V_kN=float(V/1000), T_kNm=float(M@n/1e6),
                Ct_hipotese=1., Ct_apenas_referencia=ct_ref,
                Ct_necessario_ruptura=float(max(0., N)*aco.ga2/(a*aco.fu)),
                Ny_kN=ref['Ny']/1000, Ntu_ref_kN=ref['Ntu']/1000,
                NtRd_ref_kN=ref['NtRd']/1000, NcRd_kN=None,
                Vy_kN=ref['Vy']/1000, Vu_kN=ref['Vu']/1000, VRd_kN=ref['VRd']/1000,
                U_tracao_ref=float(max(N, 0.)/ref['NtRd']),
                U_compressao_escoamento_ref=float(max(-N, 0.)/ref['Ny']),
                U_cisalhamento=float(V/ref['VRd']),
                sigma_linear_min_MPa=float(sig.min()), sigma_linear_max_MPa=float(sig.max()),
                U_sigma_linear_ref=float(np.abs(sig).max()*aco.ga1/aco.fy))


def _perfil(q, fk, aco):
    """No corpo acima do corte o sinal da ação da base é oposto ao de q.applied."""
    altura = getattr(q, "corte_z", 16.)
    z = q.t/2 + altura
    zz = q.xyz[q.hexes, 2]
    i = np.flatnonzero((np.abs(zz[:, :4]-z).max(axis=1) < _TOL)
                       & (zz[:, 4:].min(axis=1) > z+_TOL))
    p = q.xyz[q.hexes[i, :4]]
    _exigir(len(i) and np.array_equal(p[:, :, :2], q.xy[q.c[q.W]]),
            f"O perfil não possui o corte conforme esperado a {altura:g} mm.")
    f = -fk[i, :4]
    df = norm(f.sum((0, 1)) - q.applied[:3])
    dm = norm(np.cross(p, f).sum((0, 1)) - q.applied[3:])
    _exigir(df < .1 and dm < 20., f"Corte do W sem equilíbrio: {df:.5g} N, {dm:.5g} N mm.")
    y = p[:, :, 1].mean(1)
    secoes = []
    yi = q.geo.yi
    for nome, mask in [('W', np.ones(len(i), bool)), ('ExtS', y < -yi),
                       ('Alma', abs(y) < yi), ('ExtN', y > yi)]:
        secoes.append(_secao(nome, 'W' if nome == 'W' else 'parte_W', aco, _EZ,
                              p[mask], p[mask], f[mask]))
    _exigir(abs(secoes[0]['area_mm2']-sum(s['area_mm2'] for s in secoes[1:])) < _TOL,
            "Partição do W inválida.")
    return secoes, dict(residuo_F_N=float(df), residuo_M_Nmm=float(dm))


def _quadro_chapa(eixo, face, lo, hi, t):
    vertices = np.array([[lo, -t/2], [hi, -t/2], [hi, t/2], [lo, t/2]])
    return np.insert(vertices, eixo, face, axis=1)[None, :, :]


def _forcas(q, U):
    """Recupera K_e u_e dos sólidos do modelo, inclusive modos condensados."""
    from solidos import element, configs
    x = q.xyz[q.hexes]
    shape = (x-x[:, :1]).reshape(-1, 24)
    _, idx, ix = np.unique(shape.round(8), axis=0, return_index=True, return_inverse=True)
    ke = element(x[idx], configs[q.level][5])[0]
    out = np.empty_like(x)
    for i in range(0, len(x), 1024):
        sl = slice(i, i+1024)
        ue = U[q.hexes[sl]].reshape(-1, 24, 1)
        out[sl] = (ke[ix[sl]] @ ue).reshape(-1, 8, 3)
    return out


def _acoes_chapa(q, out):
    """Ações externas sobre os nós da chapa. O vínculo da arruela inclui binário."""
    if not hasattr(q, 'C') or 'force' not in out:
        return None
    f = -(q.C.T @ out['force'])
    if getattr(q, 'transfer', None) is not None:
        from solidos import G
        f -= q.transfer.T @ ((2*G*q.par.ta)*(q.transfer @ out['u']))
    m = q.nn*(q.n+1)
    return f[:3*m].reshape(-1, 3) + q.load[:m]


def _externos(q, out, fk, aco):
    """Cortes completos da chapa. Cargas no plano pertencem ao lado do perfil."""
    X = q.xy[q.c]
    ext = _acoes_chapa(q, out)
    run = []
    xf, pe = q.geo.xf, q.geo.ye + q.leg
    for j, p, id_corte in [(0, xf, 'E'), (0, xf, 'D'),
                           (1, pe, 'S'), (1, pe, 'N')]:
        lado = -1. if id_corte in ('E', 'S') else 1.
        h = lado*X[:, :, j] - p
        adj = np.flatnonzero((abs(h.min(1)) < _TOL) & (h.max(1) > _TOL))
        i = (adj[:, None] + q.nc*np.arange(q.n)).ravel()
        nos = q.hexes[i]
        mask = abs(q.xyz[nos, j]-lado*p) < _TOL
        _exigir(len(adj) and np.all(mask.sum(1) == 4)
                and not np.any((h.min(1)<-_TOL) & (h.max(1)>_TOL)),
                f"Corte {id_corte} não conforme ou intercepta furo.")
        pos, f = q.xyz[nos[mask]], fk[i][mask]
        limites = q.xy[:, 1-j]
        lo, hi = limites.min(), limites.max()
        faces = q.xyz[nos[mask]].reshape(-1, 4, 3)
        soma = (np.ptp(faces[:, :, 1-j], axis=1)*np.ptp(faces[:, :, 2], axis=1)).sum()
        _exigir(abs(soma-(hi-lo)*q.t) < _TOL, "Corte com perda de área.")
        v = _quadro_chapa(j, lado*p, lo, hi, q.t)
        sec = _secao('Chapa_'+id_corte, 'chapa_inteira', aco, -lado*np.eye(3)[j], v, pos, f)
        # Se toda a arruela está além do plano, as forças da fundação e das
        # hastes bastam para uma conferência independente por corpo livre.
        ard = lado*q.xyz[-4:, j] > p
        pad = lado*X[q.pads[ard], :, j]
        sec['residuo_externo_N'] = None
        if len(pad) and pad.min() > p + _TOL:
            fora = lado*q.xy[:, j] > p+_TOL
            esperado = out['R'][ard].sum(0)-_EZ*out['P'][fora].sum()
            err = norm(f.sum(0) - esperado)
            _exigir(err < .1, f"Chapa {id_corte} sem equilíbrio: {err:.5g} N.")
            sec['residuo_externo_N'] = float(err)
        sec['residuo_nodal_F_N'] = None
        sec['residuo_nodal_M_Nmm'] = None
        if ext is not None:
            pontos = q.xyz[:len(ext)]
            livre = lado*pontos[:, j] > p + _TOL
            df = norm(f.sum(0)+ext[livre].sum(0))
            dm = norm(np.cross(pos, f).sum(0)+np.cross(pontos[livre], ext[livre]).sum(0))
            _exigir(df < .1 and dm < 20., f"Chapa {id_corte}: resíduos {df:.5g} N, {dm:.5g} N mm.")
            sec.update(residuo_nodal_F_N=float(df), residuo_nodal_M_Nmm=float(dm))
        run.append(sec)
    return run


def _interpolar(q, U, ie, eixo):
    """Trações de Cauchy no meio da primeira fileira livre, sem extrapolar tensões.

    Os pares de Gauss recebem peso 1/2 em direção normal ao corte. Os
    outros dois eixos mantêm a quadratura 2×2. Somente HEX8 ortogonais.
    """
    from solidos import D, NS, element, configs, sgn
    R = q.xyz[q.hexes[ie]]
    L = np.ptp(R, axis=1)
    _exigir(np.allclose(R, R.mean(1)[:, None]+sgn*L[:, None]/2, atol=_TOL, rtol=0.),
            "A faixa de chapa não é ortogonal.")
    _, B, det, _ = element(R, configs[q.level][5])
    u = U[q.hexes[ie]].reshape(-1, 24)
    S = ((D@B) @ u[:, None, :, None])[:, :, :, 0]
    ia, ib = (np.flatnonzero(sgn[:, eixo] == s) for s in (-1, 1))
    # Ordenar pelos outros dois eixos para parear os pontos corretos.
    ib = np.array([next(k for k in ib if np.sum(sgn[k] != sgn[i]) == 1) for i in ia])
    P = NS@R
    pos = (P[:, ia] + P[:, ib])/2
    S = (S[:, ia] + S[:, ib])/2
    wt = (det[:, ia] + det[:, ib])/L[:, eixo, None]
    return pos, S, wt


def _estacoes(pos, S, wt, eixo, dir_, centro, esp, aco, faces):
    """Lineariza a tensão normal na espessura, sem cruzar estações vizinhas."""
    e = 3-eixo-dir_
    x, inv = np.unique(pos[:, :, dir_].ravel().round(8), return_inverse=True)
    def integral(a):
        return np.bincount(inv.ravel(), weights=(a*wt).ravel())
    z = pos[:, :, e]-centro
    a = integral(np.ones_like(wt))
    _exigir(np.max(abs(integral(z)/a)) < _TOL and
            np.max(abs(integral(z*z)/a - esp**2/12)) < _TOL, "Espessura incompatível.")
    sig = S[:, :, eixo]
    mem = integral(sig)/a
    flex = 6*integral(sig*z)/(a*esp)
    extremos = np.column_stack([mem-flex, mem+flex])
    i, k = np.unravel_index(abs(extremos).argmax(), extremos.shape)
    p, q = [(3, 4), (3, 5), (4, 5)][eixo]
    tang = np.hypot(integral(S[:, :, p]), integral(S[:, :, q]))/a
    tau_rd = min(.6*aco.fy/aco.ga1, .6*aco.fu/aco.ga2)
    return dict(n_estacoes=int(len(x)), eixo_s="xyz"[dir_], eixo_espessura="xyz"[e],
                s_critico_mm=float(x[i]), face_critica=faces[k],
                sigma_membrana_critica_MPa=float(mem[i]), sigma_flexao_critica_MPa=float(flex[i]),
                sigma_extrema_critica_MPa=float(extremos[i, k]),
                U_sigma_local_ref=float(abs(extremos[i, k])*aco.ga1/aco.fy),
                U_tau_local_ref=float(tang.max()/tau_rd), s_tau_critico_mm=float(x[tang.argmax()]))


def _locais_perfil(q, U, aco):
    """Centro da primeira camada após a perna do filete em cada parede reta."""
    h = q.hexes[q.n*q.nc:q.efile]
    z = q.xyz[h[:, :4], 2]-q.t/2
    x, y = q.xyz[h[:, :4], :2].mean(axis=1).T
    g = q.geo
    centro_mesa = (g.ye + g.yi)/2
    partes = [('ExtS', y < -g.yi, 0, -centro_mesa, g.tf, g.bf, q.leg, ['externa','interna']),
              ('Alma', (abs(y) < g.ya) & (abs(x) < g.xw), 1, 0., g.tw, 2*g.ya, q.alma, ['E','D']),
              ('ExtN', y > g.yi, 0, centro_mesa, g.tf, g.bf, q.leg, ['interna','externa'])]
    out = []
    for nome, mask, dir_, centro, esp, largura, perna, faces in partes:
        ids = q.n*q.nc + np.flatnonzero(mask & (abs(z-perna).max(1) < _TOL))
        _exigir(len(ids), "Camada do perfil incompatível.")
        pos, S, wt = _interpolar(q, U, ids, 2)
        _exigir(abs(wt.sum()-esp*largura) < _TOL and np.ptp(pos[:, :, 2]) < _TOL,
                f"Área/plano inválido em {nome}.")
        r = _estacoes(pos, S, wt, 2, dir_, centro, esp, aco, faces)
        out.append(dict(secao=nome, altura_sobre_chapa_mm=float(pos[:, :, 2].mean()-q.t/2),
                        espessura_mm=esp, largura_mm=largura, **r))
    return out


def _faixa(q, U, aco, nome, d, ids):
    """Seção paralela a um pé de solda, com extensão igual à do cordão."""
    raiz = q.xyz[ids[:, 0]]
    ponta = q.xyz[ids[0, -1]]
    dir_ = np.argmax(np.ptp(raiz[:, :2], axis=0))
    eixo = 1-dir_
    lado = np.sign(ponta[eixo] - raiz[0, eixo])
    pe = raiz[0, eixo] + lado*d
    lo, hi = raiz[:, dir_].min(), raiz[:, dir_].max()
    _exigir(abs(lado)==1 and np.ptp(raiz[:, eixo]) < _TOL and
            np.max(abs(raiz[:, 2]-q.t/2)) < _TOL, "Raiz de solda incompatível.")
    return _faixa_plana(q, U, aco, nome, dir_, eixo, lado, pe, lo, hi)


def _faixa_plana(q, U, aco, nome, dir_, eixo, lado, pe, lo, hi):
    # Primeira fileira livre a partir do pé do filete ou da borda fundida.
    x = q.xy[q.c]
    s = x[:, :, dir_]
    r = lado*(x[:, :, eixo]-pe)
    adj = np.flatnonzero((abs(r.min(1)) < _TOL) & (r.max(1) > _TOL)
                         & (s.min(1) >= lo-_TOL) & (s.max(1) <= hi+_TOL))
    _exigir(len(adj) and np.ptp(r[adj].max(1)) < _TOL and
            abs(np.ptp(s[adj], axis=1).sum()-(hi-lo)) < _TOL,
            f"Não há uma fileira uniforme no pé {nome}.")
    afast = r[adj].max()/2
    face = pe + lado*afast
    ie = (adj[:, None] + q.nc*np.arange(q.n)).ravel()
    pos, S, wt = _interpolar(q, U, ie, eixo)
    _exigir(abs(wt.sum()-q.t*(hi-lo)) < _TOL, f"Área de integração inconsistente em {nome}.")
    n = -lado*np.eye(3)[eixo]
    # Tensão normal positiva em tração. Na chapa, a carga vertical é cisalhamento.
    trac = -lado*S[:, :, [0, 3, 4] if eixo == 0 else [3, 1, 5]]
    f = wt[:, :, None]*trac
    v = _quadro_chapa(eixo, face, lo, hi, q.t)
    sec = _secao(nome, 'faixa_chapa', aco, n, v, pos, f)
    sec.update(eixo_corte="xy"[eixo], pe_mm=float(pe), afastamento_mm=float(afast),
               s_inicial_mm=float(lo), s_final_mm=float(hi))
    sec.update(_estacoes(pos, S, wt, eixo, dir_, 0., q.t, aco, ['inferior', 'superior']))
    _exigir(sec['n_estacoes'] == 2*len(adj), "Estações de quadratura incompatíveis.")
    return sec


def avaliar_metal_base(q, out, fk=None, *, perfil=PERFIL, chapa=CHAPA):
    """Pós-processador R11. Retorna somente dados serializáveis em JSON.

    q é a malha do próprio caso. out é o dicionário de solução convergida.
    fk são forças internas consistentes por elemento [ne,8,3], em N.
    """
    U = out['U']
    _exigir(U.shape == q.xyz.shape and np.isfinite(U).all(), "Deslocamentos incompatíveis.")
    if fk is None:
        fk = _forcas(q, U)
    _exigir(fk.shape == (*q.hexes.shape, 3) and np.isfinite(fk).all(),
            "Forças internas incompatíveis.")
    _exigir(len(q.trechos)==len(q.gargantas)=={"filetes": 8, "mista": 2, "total": 0}[q.solda], "Conferir a quantidade de filetes.")
    W, eq = _perfil(q, fk, perfil)
    LW = _locais_perfil(q, U, perfil)
    CH = _externos(q, out, fk, chapa)
    FA = [_faixa(q, U, chapa, nome, d, ids)
          for (nome, d), ids in zip(q.trechos, q.gargantas)]
    g = q.geo
    if q.solda != "filetes":
        for sig, ponta in ((-1, "S"), (1, "N")):
            FA.append(_faixa_plana(q, U, chapa, "Ext"+ponta, 0, 1, sig, g.ye*sig, -g.xf, g.xf))
            for lado, lo, hi in (("E", -g.xf, -g.xi), ("D", g.xi, g.xf)):
                FA.append(_faixa_plana(q, U, chapa, "Int"+ponta+lado, 0, 1, -sig, g.yi*sig, lo, hi))
    if q.solda == "total":
        for sig, lado in ((-1, "E"), (1, "D")):
            FA.append(_faixa_plana(q, U, chapa, "Alma"+lado, 1, 0, sig, g.xw*sig, -g.ya, g.ya))
    alertas = [
        "Ações e resistências seccionais isoladas. Nenhuma aprovação automática.",
        "Ct = 1 para o W com mesas e alma conectadas. Nas demais seções é referência.",
        "Compressão limitada à referência de escoamento. Lc/r e estabilidade pendentes.",
        "Flexão, torção, interação, efeitos locais, rasgamento e fratura lamelar exigem avaliação própria.",
        "As faixas são cortes distintos. Não somar entre si nem aos cortes da chapa inteira.",
    ]
    ct = out['contato'] if 'contato' in out else getattr(q, 'ct', None)
    if ct is not None and not bool(ct):
        alertas.append("Sem contato direto nas faces livres entre W e chapa. Pode haver sobreposição numérica.")
    if any(a['residuo_nodal_F_N'] is None for a in CH):
        alertas.append("Sem matriz de contatos. O controle de momentos externos da chapa não foi realizado.")
    if any(a['residuo_externo_N'] is None for a in CH):
        alertas.append("Há corte na região da arruela. Controle externo independente parcial.")
    if any(s['U_sigma_local_ref'] > 1 for s in FA + LW):
        alertas.append("Há tensão normal linearizada local acima de fy/γa1. Rever a resistência local à flexão.")
    return dict(automatico=False, status='pesquisa', caso=str(q.caso),
                contato=None if ct is None else int(ct), t_mm=float(q.t),
                perna_mesas_mm=float(q.leg), perfil=asdict(perfil),
                chapa=asdict(chapa), equilibrio_W=eq, cortes_W=W, cortes_chapa=CH,
                acoes_F_kN=(q.applied[:3]/1e3).tolist(), acoes_M_kNm=(q.applied[3:]/1e6).tolist(),
                locais_W=LW, faixas_chapa=FA, alertas=alertas)
