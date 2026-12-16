"""Reproduz a tabela da campanha R27. O recálculo de MEF é opcional e não sobrescreve as soluções."""
from pathlib import Path
import argparse
import csv
import json
import subprocess
import sys
from math import isclose
raiz = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(raiz))
from w250.dados import ler
from w250.sensibilidade import disponiveis, integrar, entrada_mef, salvo


def executar(caso, p):
    entrada = entrada_mef(caso,p)
    cmd = [sys.executable,str(raiz/'w250'/'modelo'/'execucao.py')]
    dados = subprocess.run(cmd,check=True,input=json.dumps(entrada).encode(),stdout=subprocess.PIPE)
    return integrar(caso,json.loads(dados.stdout),p)['estudo_apoio']


def main():
    if not __debug__:raise RuntimeError('Mantenha as verificações ativas.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recalcular',choices=['todos',*disponiveis()])
    parser.add_argument('--saida',type=Path,default=raiz/'docs'/'Campanha_W250_R27.csv')
    args=parser.parse_args()
    tabela=[]
    for nome in disponiveis():
        rig=ler(nome)
        for bx,by in ((700,800),(750,900),(800,950)):
            p=dict(bx=bx,by=by,h=900.,fck=25.)
            arquivo=salvo(rig,p)
            ref=integrar(rig,arquivo,p)['estudo_apoio']
            if bx==750 and args.recalcular in ('todos',nome):
                print('Recálculo de',nome,flush=True)
                novo=executar(rig,p)
                for antes,depois in zip(ref['linhas'],novo['linhas'],strict=True):
                    for chave in ['k','Uq','Uloc','UPT','C','pico','Tmax','Umetal','Uanc','VM','Uel']:
                        a,b=antes[chave],depois[chave]
                        if a is None:assert b is None
                        else:assert isclose(a,b,abs_tol=1.e-5,rel_tol=1.e-6),(nome,chave,a,b)
            for linha in ref['linhas']:
                tab=dict(caso=nome,bx_mm=bx,by_mm=by,k0_N_mm3=ref['plano']['k0'],**linha)
                tab['incertas']=' '.join(map(str,tab['incertas']))
                tab['muda_grupo']='sim' if tab['muda_grupo'] else 'não'
                tab['mudancas_entre_apoios']=', '.join(ref['mudancas'])
                if tab['fator'] is None:tab['fator']='rígido'
                tabela.append(tab)
    assert len(tabela)==150
    print('Linhas conferidas',len(tabela))
    for k in ('erro_F_N','erro_M_Nmm'):
        print(k,max(x.get(k,0) for x in tabela))
    campos=list(dict.fromkeys(chave for linha in tabela for chave in linha))
    with args.saida.open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=campos,delimiter=';',lineterminator='\n')
        out.writeheader()
        for linha in tabela:
            out.writerow({k:(f'{v:.12g}'.replace('.',',') if isinstance(v,float) else v) for k,v in linha.items()})

if __name__=='__main__':main()
