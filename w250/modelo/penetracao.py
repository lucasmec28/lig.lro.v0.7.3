"""Penetração total (PT) em junta em T, diagnóstico elástico da seção efetiva.

A continuidade das duas faces fundidas é imposta na malha. As forças de
interface são recuperadas em dois cortes independentes, dos lados da placa e
do perfil. Uma distribuição afim por parte serve de referência para os seis
esforços. Outra, local e sensível à malha, preserva todas as forças nodais.
Nenhuma das duas autoriza a aprovação da execução. Unidades N, mm e MPa.
"""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from solidos import DNS, NS, element, configs

FY = min(345., 250.)  # W e placa A36 do modelo
GA1 = 1.10
NORMAL = FY / GA1
CORTE = 0.60 * NORMAL


def _acoes_face(q, U):
    """Forças do W sobre a placa, extraídas em cada face compartilhada."""
    pontos = q.pt_nodes + q.n*q.nn
    comum = np.zeros(len(q.xyz), bool)
    comum[pontos] = True
    assert not np.any(comum[q.up]) and not np.any(comum[q.lo])
    assert not np.any(q.load[pontos])

    def acoes(camada, lado):
        h = camada[np.any(comum[camada[:, lado]], axis=1)]
        f = np.zeros_like(q.xyz)
        for inicio in range(0, len(h), 192):
            ids = h[inicio:inicio+192]
            ke = element(q.xyz[ids], configs[q.level][5])[0]
            fk = (ke @ U[ids].reshape(len(ids), 24, 1)).reshape(-1, 8, 3)
            np.add.at(f, ids[:, lado], fk[:, lado])
        return f[pontos]

    ic = q.n*q.nc
    superior = -acoes(q.hexes[ic:ic+q.W.sum()], slice(0, 4))
    inferior = acoes(q.hexes[ic-q.nc:ic], slice(4, 8))
    # O equilíbrio é conferido nos dois lados antes da reconstrução de tensões.
    np.testing.assert_allclose(superior, inferior, rtol=1.e-7, atol=1.e-4)
    f = np.zeros((q.nn, 3))
    f[q.pt_nodes] = superior
    return f, float(np.linalg.norm(superior-inferior))


def _projecao(xy, c, f):
    """Encontra tração contínua Q4 tal que integral(N_i*t dA) = f_i.

    As coordenadas pertencem à base de interpolação, preservando a resultante
    e todos os primeiros momentos. A distribuição real entre vértices não é
    conhecida. O pico próximo de uma borda livre depende da discretização.
    """
    fator = 2./(1.+1./np.sqrt(3.))
    N = NS[:4, :4]*fator
    dn = DNS[:4, :4, :2]*fator
    jac = np.linalg.det(dn.transpose(0, 2, 1) @ xy[c][:, None])
    assert jac.min() > 1.e-7
    me = np.einsum('ga,eg,gb->eab', N, jac, N)
    m = sparse.coo_matrix((me.ravel(), (np.repeat(c, 4, axis=1).ravel(),
                                      np.tile(c, (1, 4)).ravel())),
                          shape=(len(xy), len(xy))).tocsc()
    t = spsolve(m, f)
    assert np.isfinite(t).all()
    np.testing.assert_allclose(m@t, f, rtol=1.e-8, atol=1.e-6)
    return t, N, jac


def _afim(xy, c, F, N, jac):
    """Projeção em (1, x-xc, y-yc), independente em cada retângulo PT.

    Igualar os três momentos generalizados de cada componente de tração
    conserva também o momento de torção. Hipótese elástica de referência.
    Não estabelece capacidade de redistribuição ou largura de média local.
    """
    centro = .5*(xy.min(0)+xy.max(0))
    A = np.column_stack((np.ones(len(xy)), xy-centro))
    gauss = N @ A[c]
    gram = np.einsum('egi,eg,egj->ij', gauss, jac, gauss)
    coef = np.linalg.solve(gram, A.T @ F)
    return A @ coef


def _indices(t):
    tau = np.linalg.norm(t[:, :2], axis=1)
    un, uv = np.abs(t[:, 2])/NORMAL, tau/CORTE
    return tau, un, uv, np.hypot(un, uv)


def _parte(q, nome, elementos, forcas):
    ids, inv = np.unique(q.c[elementos].ravel(), return_inverse=True)
    c = inv.reshape(-1, 4)
    xyz = q.xyz[q.n*q.nn+ids]
    F = forcas[ids]
    bruto, N, jac = _projecao(xyz[:, :2], c, F)
    t = _afim(xyz[:, :2], c, F, N, jac)
    area = float(jac.sum())
    g = q.geo
    esp, comprimento = (g.tw, 2*g.ya) if nome == 'Alma' else (g.tf, g.bf)
    assert abs(area-esp*comprimento) < 1.e-5
    # Reintegrar as tensões confirma força e momento em relação ao centro
    # da espessura da placa, inclusive o braço dos esforços horizontais.
    momentos = np.cross(xyz, F).sum(0)
    pos_gauss = N @ xyz[c]
    for campo in (bruto, t):
        df = (N @ campo[c])*jac[:, :, None]
        np.testing.assert_allclose(df.sum((0, 1)), F.sum(0), rtol=1.e-8, atol=1.e-5)
        np.testing.assert_allclose(np.cross(pos_gauss, df).sum((0, 1)), momentos,
                                   rtol=1.e-8, atol=1.e-4)
    tau, un, uv, u = _indices(t)
    tau_br, un_br, uv_br, u_br = _indices(bruto)
    i_br = int(u_br.argmax())
    # A interação quadrática é uma cautela adicional nesta triagem. A
    # Tabela 9 apresenta as resistências de cada componente separadamente.
    pontos = [dict(x_mm=float(x), y_mm=float(y), sigma_MPa=float(s),
                   tx_MPa=float(tx), ty_MPa=float(ty), tau_MPa=float(v),
                   Un=float(a), Uv=float(b), Umax=float(m), U_pico_pt=float(r))
              for (x, y, _), (tx, ty, s), v, a, b, m, r in zip(xyz, t, tau, un, uv, u, u_br)]
    pico = pontos[int(u.argmax())]
    return dict(nome=nome, espessura_mm=esp, comprimento_mm=comprimento, area_mm2=area,
                F_kN=(F.sum(0)/1.e3).tolist(), M_kNm=(momentos/1.e6).tolist(),
                Un=float(un.max()), Uv=float(uv.max()), Umax=float(u.max()),
                x_mm=pico['x_mm'], y_mm=pico['y_mm'],
                sigma_MPa=pico['sigma_MPa'], tau_MPa=pico['tau_MPa'],
                U_pico_pt=float(u_br[i_br]), Un_pico_pt=float(un_br.max()),
                Uv_pico_pt=float(uv_br.max()), sigma_pico_pt_MPa=float(bruto[i_br, 2]),
                tau_pico_pt_MPa=float(tau_br[i_br]), x_pico_pt_mm=float(xyz[i_br, 0]),
                y_pico_pt_mm=float(xyz[i_br, 1]),
                estacoes=pontos, celulas=c.tolist())


def avaliar_penetracao(q, U):
    """Seções de PT e resultantes da parte soldada por penetração total."""
    if not q.pt:
        return None
    forcas, erro = _acoes_face(q, U)
    partes = [_parte(q, nome, ids, forcas) for nome, ids in q.pt.items()]
    pico = max(partes, key=lambda x: x['Umax'])
    local = max(partes, key=lambda x: x['U_pico_pt'])
    g = q.geo
    def mm(x):
        return format(x, 'g').replace('.', ',')
    premissas = [
        f'Continuidade plena em cada mesa de {mm(g.bf)} × {mm(g.tf)} mm. Não se creditam os raios de concordância.',
        'Ações e momentos no centro da espessura da placa. Tração positiva. O cisalhamento combina as duas direções.',
        'ABNT NBR 8800:2024, 6.2.5.1 e Tabela 9. Menor resistência ao escoamento de 250 MPa, com γa1 de 1,10.',
        'Umax considera uma distribuição afim independente em cada retângulo soldado, conservando as forças e todos os primeiros momentos. É uma referência em revisão.',
        'Un e Uv são máximos independentes. O máximo da interação quadrática simultânea é uma triagem adicional do modelo.',
        'U_pico_pt é o pico da projeção nodal consistente Q4. É sensível à malha nas bordas e terminações. Não há critério validado de redistribuição ou aprovação por esses índices.',
        'Confirmar compatibilidade do consumível, espessura efetiva, chanfro, acesso, procedimento de soldagem e inspeção. A execução não foi verificada.',
        'Na junta em T com chapa de espera não retirada, verificar Charpy V de no mínimo 27 J a temperatura máxima de 4 °C, conforme 6.2.4.2.',
    ]
    if q.solda == 'total':
        premissas.append(f'PT na alma em {mm(2*g.ya)} × {mm(g.tw)} mm. Confirmar a extensão útil, as aberturas de acesso e as terminações. O modelo não desconta recortes do perfil.')
    else:
        premissas.append('Os filetes da alma e a penetração nas mesas são verificados separadamente no mesmo modelo de equilíbrio, conforme 6.2.3.')
    return dict(modo=q.solda, automatico=False, partes=partes, premissas=premissas,
                area_mm2=sum(p['area_mm2'] for p in partes),
                F_kN=np.sum([p['F_kN'] for p in partes], axis=0).tolist(),
                M_kNm=np.sum([p['M_kNm'] for p in partes], axis=0).tolist(),
                fy_MPa=FY, ga1=GA1, normal_Rd_MPa=NORMAL, corte_Rd_MPa=CORTE,
                Un=max(p['Un'] for p in partes), Uv=max(p['Uv'] for p in partes),
                Umax=pico['Umax'], critico=pico['nome'], erro_faces_N=erro,
                U_pico_pt=local['U_pico_pt'], critico_pico_pt=local['nome'],
                x_pico_pt_mm=local['x_pico_pt_mm'], y_pico_pt_mm=local['y_pico_pt_mm'],
                Un_pico_pt=max(p['Un_pico_pt'] for p in partes),
                Uv_pico_pt=max(p['Uv_pico_pt'] for p in partes))
