"""Textos e valores compartilhados pela tela, pelo Word e pela exportação Markdown."""
from .premissas import indice_solda as ind


def f(v, n=2):
    return "—" if v is None else f"{v:.{n}f}".replace(".", ",")


def hipotese(obj):
    d = obj["r29"]
    if d["soldada"]:
        regra = (f"Quatro arruelas superiores soldadas com filetes de {f(d['perna'],1)} mm. "
                 "Cada haste recebe Vx/4 e Vy/4 com ajuste e montagem compatíveis.")
    else:
        regra = ("Arruelas superiores soltas. Cada componente de corte solicita as duas hastes "
                 "da fileira voltada para o seu sentido, após acomodação da folga.")
    return (regra + " Sem atrito, protensão ou torção. O modelo estático não prevê a sequência de "
            "contato nem o deslizamento. A repartição biaxial é uma hipótese de estudo.")


def textos(obj, curta=False):
    d, r, hs = obj["r29"], obj["resumo"], obj["hastes"]
    ar = max(d["arruelas"], key=lambda a:a["U"])
    m = d["metal"]["critico"]
    lista = [hipotese(obj), *d["avisos"]]
    if d["soldada"]:
        lista.append(f"Perna adotada de {f(d['perna'],1)} mm. Limites de {f(ar['perna_min_mm'],1)} a "
                     f"{f(ar['perna_max_mm'],1)} mm no detalhe estudado. Índice da solda "
                     f"{ind(max(a['Usolda'] for a in d['arruelas']))}.")
    lista.extend([
        f"Arruela A572 Gr. 50 de {f(r['arruela'],0)} × {f(r['arruela'],0)} × {f(r['ta'],1)} mm. "
        f"Furo Ø{f(ar['dfa_mm'])} mm. Controle crítico em H{ar['haste']} • {ar['critico']} "
        f"com índice {ind(d['Uarruela'])}.",
        f"Metal-base • {m['parte']}, {m['secao']}, {m['controle']}. Índice {ind(m['U'])}. "
        "O controle local inclui normal e cisalhamento. Verificar separadamente a execução e o acesso."
    ])
    if curta:
        lista.append("ABNT NBR 8800:2024 para o aço. AISC DG1 e ACI 318-19 como referências complementares.")
        return lista
    lista.extend([
        f"V = {f(d['Vsd_kN'],3)} kN. Plano do corte a {f(d['z_mm'])} mm acima do plano médio. "
        f"Braço até a raiz de cálculo = {f(r['braco'])} mm, sem apoio lateral do graute.",
        "O índice de transferência inclui √[(T/Ft,Rd)² + (V/Fv,Rd)²] e a pressão no furo solicitado. "
        "A resistência da haste à flexão entra separadamente em Uel. A borda e o pryout do concreto são verificados por grupo.",
        f"Anel equivalente de Roark, Tabela 11.2, caso 1k. Desvio radial de montagem δ = {f(ar['deslocamento_mm'])} mm. "
        "mSd = T g/(4π) e mRd = 345 ta²/(6 × 1,10). "
        f"Raios a, b e c de {f(ar['a_mm'])}, {f(ar['b_mm'])} e {f(ar['c_mm'])} mm. g = {f(ar['g'],4)}.",
        f"Resistências à tração em kN • flexão {f(ar['Tflex_N']/1000)}, punção {f(ar['Tpunc_N']/1000)} "
        f"e apoio {f(ar['Tapoio_N']/1000)}. Punção no perímetro do furo, apoio pela menor resistência das superfícies comprimidas.",
    ])
    if d["soldada"]:
        h = hs[0]
        lista.extend([
            "ABNT NBR 8800:2024, 6.7.2.5 por analogia. α = 1,45 (tp + ta/2) fub γa1 / (db fyb γa2) "
            f"= {f(h['alfa'],3)}. B = 1 + α². Adota-se a maior tração simultânea no termo subtraído.",
            "Vs,i = [√(B Fv,Rd² − (0,533 Ti)²) − 0,533 α Tmáx] / B. "
            "VRd,i limitado ainda pela interação de tração e corte e por 5 db² × 0,85 fck / 1,4.",
            f"ΣVRd,i = {f(d['VRd_grupo_kN'])} kN. A soma só é mobilizável se cada haste atender à sua parcela. "
            f"Furo da arruela • contato {f(ar['Vcontato_N']/1000)} kN e rasgamento {f(ar['Vrasgamento_N']/1000)} kN.",
            f"Filete E70 no perímetro. Fv,Rd integral = {f(ar['Fv_N']/1000)} kN. "
            f"qSd = {f(ar['qsd_N_mm'])} N/mm e qRd = 0,60 × 485 × perna / (√2 × 1,35) = {f(ar['qrd_N_mm'])} N/mm. "
            "qSd é o maior entre Fv,Rd/(4s) e √[(V/4s)² + (V e s/(√2 I))²]. "
            "I = 2s³/3 e e = tp/2 + 0,75ta. s é o lado da arruela."
        ])
    else:
        lista.append("Parede da placa após acomodação • Fc,Rd = mín(1,2 ℓf, 2,4 db) tp fu / 1,35. "
                     "Controle complementar por analogia, sem comprovação da transferência no furo alargado.")
    lista.append("Metal-base • U = máx(Un, Uv, √(σ² + 3τ²) × 1,10/fy). Nas faixas, envolvem-se os extremos "
                 "de cada seção. Nas interfaces dos filetes, usam-se forças por comprimento e espessura resistente. "
                 "A interação elástica local é um controle adicional do estudo.")
    return lista


def tabelas(obj, curta=False):
    d, hs = obj["r29"], obj["hastes"]
    ars = d["arruelas"]
    saida = [("Corte de cálculo e índices por haste",
              ["Haste", "Vx (kN)", "Vy (kN)", "V (kN)", "Uel", "Transf.", "Arruela"],
              [[str(h["haste"]), f(h["Vx_kN"]), f(h["Vy_kN"]), f(h["V_kN"]),
                ind(h["Uel"]), ind(h["Utransf"]), ind(a["U"])] for h,a in zip(hs,ars)])]
    if curta:
        return saida
    def controles(nome, campos):
        saida.append((nome, ["Haste"] + [c for k,c in campos],
                      [[str(a["haste"])] + [ind(a[k]) for k,c in campos] for a in ars]))
    controles("Arruela sob a porca superior", [("Uflexao","Flexão"),("Upuncao","Punção"),
                                             ("Uapoio","Apoio"),("Udetalhe","Detalhe")])
    if d["soldada"]:
        controles("Arruela soldada e filete periférico", [("Ucontato","Contato"),("Urasgamento","Rasgamento"),
                                                       ("Usolda","Solda"),("Umetal","Metal-base")])
        saida.append(("Resistência ao corte das hastes em kN", ["Haste","Vs","Vc","Vi","VRd,i","V/VRd,i"],
                      [[str(h["haste"]),*[f(h[k]) for k in ("Vs_kN","Vc_kN","Vi_kN","VRd_kN")],
                        "Esgotada" if h["UVrd"] is None else ind(h["UVrd"])] for h in hs]))
    linhas = d["metal"]["linhas"]
    # Apresentar o maior índice em cada parte e tipo de controle. Demais seções no JSON.
    criticos = {}
    for l in linhas:
        criticos.setdefault((l["parte"],l["controle"]), l)
    saida.append(("Metal-base por tipo de controle", ["Parte","Seção","Controle","Un","Uv","U"],
                  [[l["parte"],l["secao"],l["controle"],*[ind(l[k]) for k in ("Un","Uv","U")]]
                   for l in criticos.values()]))
    return saida
