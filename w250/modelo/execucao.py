"""MEF elástico R11 com pós-processamento de soldas R17. Usar com as assertivas ativas."""
from junta import *
from verificacoes import avaliar,serial
from metal_base import avaliar_metal_base
from analisar_mb import resumo
from redistribuicao import incorporar
from placa import leitura_placa
from campos import extrair, assinatura
from pathlib import Path
import sys
from contextlib import redirect_stdout
pasta=Path(__file__).resolve().parent
acoes_ref={'B':[-100.,15/np.sqrt(2),15/np.sqrt(2),12.,-16.],'T1':[-160.,0.,0.,0.,0.],'C1':[600.,0.,0.,0.,0.]}
def calcular(acoes,t=32,d=10,tipo='D38',hef=400.,i=8,escala=1.,curta=False,ct=0,nome=None,log=False):
    if not __debug__:raise RuntimeError("Não use -O, mantenha as verificações ativas.")
    if not all(map(np.isfinite,[*acoes,escala,hef])) or not any(acoes) or len(acoes)!=5:raise ValueError("Ações não finitas ou nulas.")
    if not (100<=hef<=635 and .5<=escala<=2. and t in [19,22,25,32,38,44.5,50,63] and d in [6,8,10] and i in configs and tipo in ['D32','D38','D44']):raise ValueError('Parâmetros fora do intervalo de estudo.')
    c='B' if any(acoes[1:]) else ('C1' if acoes[0]>0 else 'T1')
    q=montar(c,t,d,i,tipo,ct,acoes,hef,curta)
    padrao=f'{c}_{tipo}_{i}_{d}'
    f=pasta/'inicios'/(padrao+'.npz')
    seed=None
    if f.exists() and not os.getenv('FRIO'):
        seed=np.load(f)['active']
    elif not os.getenv("FRIO") and (pasta.parent/"resultados.zip").is_file():
        from io import BytesIO
        from zipfile import ZipFile
        with ZipFile(pasta.parent/"resultados.zip") as pacote:
            chave="inicios/"+f.name
            if chave in pacote.namelist():
                with np.load(BytesIO(pacote.read(chave)),allow_pickle=False) as arquivo:
                    seed=arquivo['active']
    try:
        r=resolver(q,escala,inicio=seed,log=log)
    except (ValueError,ArithmeticError):
        if seed is None:raise
        r=resolver(q,escala,log=log)
    if nome and (not f.exists() or (t==32 and hef==400 and not ct and escala==1 and not curta)):np.savez_compressed(f,active=r['active'])
    v=avaliar(q,r,escala);m=avaliar_metal_base(q,r);m.update(id=nome or 'Livre',serie='R11',malha=label(i),tipo=tipo)
    vm_por_elemento=[]
    v.update(metal=m,placa=leitura_placa(q,r,vm_por_elemento))
    v['campos']=extrair(q,r,vm_por_elemento)
    assert max(v['campos']['vm'])==v['placa']['VM']['indice']
    # Distribuição nodal do apoio rígido. Somente controle médio e posição da resultante.
    P=r['P'];area=q.area0
    z=P.sum()
    v['apoio']=dict(C_kN=z/1e3,centro_mm=(P@q.xy/z).tolist() if z>.01 else None,area_ativa_mm2=area[P>1e-4].sum(),
        area_bruta_menos_furos_mm2=(410*550 if tipo=='D44' else 340*470)-4*np.pi*q.par.rad**2)
    v['resumo'].update(resumo(m),curta=curta,VM=v['placa']['VM']['indice'])
    v['campos']['assinatura']=assinatura(v)
    return v if ct else incorporar(v)
def serializar(v):
    return json.dumps(v,default=serial,ensure_ascii=False,indent=1,allow_nan=False)
if __name__=='__main__':
    entrada=json.loads(sys.stdin.read())
    if set(entrada)-{"acoes","t","d","tipo","hef","i","escala","curta"}:
        raise ValueError("Use o arquivo de entradas exportado pelo modelo 3D.")
    with redirect_stdout(sys.stderr):v=calcular(**entrada)
    print(serializar(v))
