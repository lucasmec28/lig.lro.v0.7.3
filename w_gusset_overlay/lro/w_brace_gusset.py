"""W web lap joint to a gusset on a W column flange: principal planar checks.

N, mm, MPa internally. Applied actions are already factored; never factor them.
The ordinary static end-axis idealization was explicitly specified by the
responsible designer on 2026-11-26, by analogy with NBR 6.1.8.2. It is recorded,
not misrepresented as a W-specific prescriptive exemption or physical symmetry.
"""
from dataclasses import dataclass, asdict, fields
import json
import math
from .models import profiles, STEELS, BOLTS

FAMILY = 'Contraventamento W–gusset–coluna W'
REVISION = 'WWG-R04'
PROJECT_UNITS = {'force':'N', 'length':'mm', 'stress':'MPa', 'angle':'deg'}
MAX_PROJECT_BYTES = 1_000_000
AUTO_BRACE_K = 2.0
AUTO_BRACE_REFERENCE = ('Hipótese de projeto adotada pelo responsável técnico em 27/11/2026: '
    'trecho recortado idealizado como balanço, com raiz fixada no W completo e sem crédito '
    'de contenção lateral ou rotacional pelo grupo de parafusos. '
    'L = comprimento total recortado; K = 2,0; Le = 2 × L. '
    'Não constitui fator específico prescrito pela NBR 8800 nem verificação global da diagonal.')
AUTO_GUSSET_K = 1.2
AUTO_GUSSET_REFERENCE = ('K = 1,20 para gusset apoiado em uma única borda; L no eixo da faixa, '
    'da face da coluna à seção junto aos parafusos mais próximos da coluna. '
    'Critério complementar: AISC Manual (1995), conforme Dowswell (2006), Tabela 1; '
    'RISAConnection, Vertical Brace Connections, Compression Checks. Resistências pela NBR 8800. '
    'Mantida a idealização estática da união unilateral declarada pelo responsável técnico.')
GUSSET_LE_NOTE = ('Le da faixa do gusset é o comprimento efetivo usado para verificar a flambagem da faixa comprimida da chapa, '
    'na direção da diagonal. A faixa é uma parte idealizada da chapa no modelo de cálculo. '
    'Não é a altura vertical do gusset, o comprimento de sua borda nem o comprimento total da diagonal. '
    'Le = K × L: L é o comprimento livre considerado no método e K representa os vínculos. '
    'No croqui, G eixo mede da face da coluna à primeira posição de parafusos, ao longo do eixo da diagonal. '
    'No modo automático desta tipologia, adota-se L = G eixo e K = 1,20, portanto Le = 1,20 × G eixo. '
    'A medida acompanha os perfis, a inclinação e a posição dos parafusos. O modo manual fica nos ajustes avançados.')
BRACE_LE_NOTE = ('O comprimento do recorte é obtido automaticamente da geometria: distância da ponta ao primeiro '
    'parafuso + passos longitudinais + distância do último parafuso à ponta do gusset + folga de 10 mm. '
    'A medida vai da ponta da diagonal até o retorno das mesas completas. Não informe aqui o comprimento '
    'total da barra usado no Robot. No modelo local em balanço adotado para esta tipologia, '
    'K = 2,0 e Le = 2 × comprimento do recorte. L e Le acompanham automaticamente o arranjo de parafusos. '
    'O K local não vem da condição bi-rotulada da diagonal inteira.')
NBR = 'ABNT NBR 8800:2024 / Errata 1:2025'
GA1, GA2, GW2, E, G = 1.10, 1.35, 1.35, 200000., 77000.
HOLES = {12.7:14.2875,15.875:17.4625,19.05:20.6375,22.225:23.8125,25.4:28.575,
         16.:18.,20.:22.,22.:24.,24.:27.,27.:30.,30.:33.}
EDGES = {12.7:19.,15.875:22.,19.05:25.,22.225:28.,25.4:32.,16.:22.,20.:26.,22.:28.,24.:30.,27.:34.,30.:38.}
END_AXIS_CRITERION = ('Critério do responsável técnico, confirmado em 26/11/2026: idealização estática '
    'de extremidade por analogia a 6.1.8.2, desprezando o efeito da excentricidade da união unilateral. '
    'Restrito ao esforço axial estático; não constitui dispensa normativa expressa para todo W recortado.')

@dataclass(frozen=True)
class Case:
    project: str = ''
    brace: str = ''
    column: str = ''
    tension_N: float = 0.
    compression_N: float = 0.
    theta: float = 0.
    plate_t: float = 0.
    rows: int = 0                 # stations ALONG brace
    columns: int = 0              # bolt lines ACROSS depth
    pitch: float = 0.
    gauge: float = 0.
    brace_end: float = 0.         # end to first station, along brace
    gusset_end: float = 0.        # last station to gusset tip
    top_margin: float = 0.        # at gusset tip; not silently derived
    db: float = 0.
    weld_leg: float = 0.
    brace_steel: str = 'ASTM A572 Gr.50'
    column_steel: str = 'ASTM A572 Gr.50'
    plate_steel: str = 'ASTM A36'
    bolt: str = 'ASTM F3125 A325'
    threads: bool = True
    drilled: bool = False
    fw: float = 485.
    column_end: float = 0.        # conservative end condition unless changed
    pretensioned: bool = False
    Le_brace: float = 0.          # diagnostic: largest effective flexural length
    Le_gusset: float = 0.
    stability_source: str = ''
    column_restrained: bool = False
    stability_mode: str = 'auto'
    L_brace_source: str = 'cope'
    L_gusset_source: str = 'manual'
    L_brace: float = 0.
    L_gusset: float = 0.
    K_brace: float = 0.
    K_gusset: float = 0.
    gusset_stability_mode: str = 'auto'

    def to_dict(self):
        catalog=profiles()
        return {'schema_version':1, 'app_version':REVISION,
                'connection_type':'w_brace_gusset', 'units':dict(PROJECT_UNITS),
                'connection':asdict(self),
                'catalogue_profiles':{part:asdict(catalog[name]) if name else None
                                      for part,name in [('brace',self.brace),('column',self.column)]}}

    @staticmethod
    def from_dict(data):
        """Restore inputs, including unfinished drafts, without assuming missing data."""
        if (not isinstance(data,dict) or data.get('connection_type')!='w_brace_gusset'
                or type(data.get('schema_version')) is not int or data['schema_version']!=1):
            raise ValueError('Selecione um projeto JSON da ligação W–gusset–coluna W (formato 1).')
        if data.get('units')!=PROJECT_UNITS:
            raise ValueError('Unidades do arquivo incompatíveis: esperado N, mm, MPa e graus.')
        values=data.get('connection')
        if not isinstance(values,dict):raise ValueError('O arquivo não contém as entradas da ligação.')
        expected={f.name for f in fields(Case)}
        missing=expected-set(values);unknown=set(values)-expected
        if missing:raise ValueError('Entradas ausentes: '+', '.join(sorted(missing))+'.')
        if unknown:raise ValueError('Entradas não reconhecidas: '+', '.join(sorted(unknown))+'.')
        values=dict(values)
        for f in fields(Case):
            value=values[f.name]
            if f.type is float:
                if not valid_number(value) or value<0:
                    raise ValueError(f'{f.name}: esperado número finito não negativo.')
                values[f.name]=float(value)
            elif type(value) is not f.type:
                raise ValueError(f'{f.name}: tipo de entrada inválido.')
        for key in ('rows','columns'):
            if not 0<=values[key]<=100:raise ValueError(key+': esperado inteiro entre 0 e 100.')
        catalog=profiles()
        snapshots=data.get('catalogue_profiles')
        if not isinstance(snapshots,dict) or set(snapshots)!={'brace','column'}:
            raise ValueError('Propriedades dos perfis ausentes no arquivo.')
        for part in ('brace','column'):
            name=values[part]
            if name and (name not in catalog or catalog[name].family!='W'):
                raise ValueError('Perfil W não disponível no catálogo: '+name+'.')
            if snapshots[part]!=(asdict(catalog[name]) if name else None):
                raise ValueError('Propriedades do perfil diferem do catálogo atual: '+part+'.')
        options={'db':[0.,*HOLES], 'bolt':['ASTM F3125 A325','ASTM F3125 A490'],
                 'fw':[485.,415.], 'stability_mode':['auto','direct','k_l'], 'gusset_stability_mode':['auto','direct','k_l'],
                 'L_brace_source':['manual','cope','after_last'],
                 'L_gusset_source':['manual','axis_to_first']}
        for key in ('brace_steel','column_steel','plate_steel'):
            options[key]=[k for k,s in STEELS.items() if (s.plate_allowed if key=='plate_steel' else s.rolled_allowed)]
        for key,allowed in options.items():
            if values[key] not in allowed:raise ValueError(key+': opção não disponível no formulário.')
        return Case(**values)

def project_json(c):
    return json.dumps(c.to_dict(),ensure_ascii=False,indent=2,allow_nan=False)

def read_project(raw):
    if len(raw)>MAX_PROJECT_BYTES:raise ValueError('Projeto maior que 1 MB.')
    def unique_keys(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError('Campo repetido no JSON: '+key+'.')
            result[key]=value
        return result
    def invalid_constant(value):raise ValueError('Número inválido no JSON: '+value+'.')
    try:
        return Case.from_dict(json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique_keys,parse_constant=invalid_constant))
    except (UnicodeError,json.JSONDecodeError,RecursionError) as exc:
        raise ValueError('Arquivo JSON inválido ou ilegível.') from exc

def demo():
    """Explicit, hypothetical UI example, never a project assumption."""
    return Case(project='EXEMPLO ILUSTRATIVO — substituir pelos dados do projeto',
        brace='W 250 x 22,3',column='W 310 x 38,7',tension_N=60000.,compression_N=30000.,
        theta=40.,plate_t=12.7,rows=3,columns=2,pitch=65.,gauge=70.,brace_end=40.,
        gusset_end=40.,top_margin=20.,db=19.05,weld_leg=6.)

def valid_number(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def input_errors(c):
    errors=[]; catalog=profiles()
    for field in ('brace','column'):
        if getattr(c,field) not in catalog or catalog[getattr(c,field)].family != 'W':
            errors.append('Selecione um perfil W válido para '+('a diagonal.' if field=='brace' else 'a coluna.'))
    for field in ('theta','plate_t','pitch','brace_end','gusset_end','db','weld_leg','fw'):
        if not valid_number(getattr(c,field)) or getattr(c,field)<=0:errors.append(field+': informe um valor positivo.')
    for field in ('gauge','top_margin','column_end','tension_N','compression_N','Le_brace','Le_gusset','L_brace','L_gusset','K_brace','K_gusset'):
        if not valid_number(getattr(c,field)) or getattr(c,field)<0:errors.append(field+': informe um valor não negativo.')
    for field in ('rows','columns'):
        if not isinstance(getattr(c,field),int) or isinstance(getattr(c,field),bool) or not 1<=getattr(c,field)<=100:
            errors.append(field+': quantidade inteira entre 1 e 100.')
    if not errors and c.rows*c.columns>400:errors.append('Máximo computacional de 400 parafusos por grupo.')
    if valid_number(c.theta) and not 0<c.theta<90:errors.append('Inclinação deve estar entre 0° e 90°, sem incluir os extremos.')
    if c.db not in HOLES:errors.append('Diâmetro de parafuso não disponível.')
    if c.bolt not in BOLTS:errors.append('Classe do parafuso não disponível.')
    for field in ('brace_steel','column_steel','plate_steel'):
        if getattr(c,field) not in STEELS:errors.append('Aço não disponível: '+field)
    if valid_number(c.gauge) and isinstance(c.columns,int) and c.columns>1 and c.gauge<=0:
        errors.append('Espaçamento transversal deve ser positivo para mais de uma coluna.')
    if c.stability_mode not in ('auto','direct','k_l'):errors.append('Modo de entrada da estabilidade não reconhecido.')
    if c.gusset_stability_mode not in ('auto','direct','k_l'):errors.append('Modo de estabilidade do gusset não reconhecido.')
    if c.L_brace_source not in ('manual','cope','after_last'):errors.append('Referência de L da diagonal não reconhecida.')
    if c.L_gusset_source not in ('manual','axis_to_first'):errors.append('Referência de L do gusset não reconhecida.')
    return errors

def point(g,s,q):
    co,si=g['co'],g['si'];return (g['ox']+s*co-q*si,s*si+q*co)

def chord(poly,s):
    """Exact chord in (s,q), excluding tangencies of zero width."""
    values=[]
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if abs(a-c)<1e-9:
            if abs(s-a)<1e-8:values.extend((b,d))
        elif min(a,c)-1e-8<=s<=max(a,c)+1e-8:
            f=(s-a)/(c-a)
            if -1e-8<=f<=1+1e-8:values.append(b+f*(d-b))
    return (min(values),max(values)) if values else None

def edge_distance(poly,p):
    """Distance to physical polygon boundaries, positive only for interior points."""
    signs=[];dist=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        vx,vy=b[0]-a[0],b[1]-a[1];wx,wy=p[0]-a[0],p[1]-a[1]
        signs.append(vx*wy-vy*wx);l2=vx*vx+vy*vy
        f=max(0.,min(1.,(wx*vx+wy*vy)/l2))
        dist.append(math.hypot(wx-f*vx,wy-f*vy))
    inside=all(s>=-1e-8 for s in signs) or all(s<=1e-8 for s in signs)
    return min(dist)*(1 if inside else -1)

def geometry(c):
    errors=input_errors(c)
    if errors:raise ValueError('; '.join(errors))
    b=profiles()[c.brace];col=profiles()[c.column]
    co=math.cos(math.radians(c.theta));si=math.sin(math.radians(c.theta))
    ox=10.+b.d*si/2
    first=c.brace_end;last=first+(c.rows-1)*c.pitch;tip=last+c.gusset_end
    qbottom=-b.d/2-20.;qtop=b.d/2+c.top_margin
    g=dict(co=co,si=si,ox=ox,brace=asdict(b),column=asdict(col),first=first,last=last,tip=tip,
           cope=tip+10.,dh=HOLES[c.db],dh_net=HOLES[c.db]+(0. if c.drilled else 2.))
    lower=point(g,tip,qbottom);upper=point(g,tip,qtop)
    lower_root=(0.,lower[1]-lower[0]*si/co)
    upper_root=(0.,upper[1]-upper[0]*math.tan(math.radians(c.theta-35.)))
    xy=[lower_root,lower,upper,upper_root]
    sq=[((x-ox)*co+y*si,-(x-ox)*si+y*co) for x,y in xy]
    coords=[(first+i*c.pitch,(j-(c.columns-1)/2)*c.gauge) for i in range(c.rows) for j in range(c.columns)]
    g.update(polygon=xy,polygon_sq=sq,bolts=coords,bolt_xy=[point(g,*p) for p in coords],
             root_y0=lower_root[1],root_y1=upper_root[1],root_length=upper_root[1]-lower_root[1],
             n=c.rows*c.columns,Ag_rec=b.d*b.tw,An_rec=(b.d-c.columns*g['dh_net'])*b.tw,
             lap_e=(b.tw+c.plate_t)/2)
    # Width screen only, not an automatic Whitmore/stability qualification.
    limits=chord(sq,first);spread=(c.columns-1)*c.gauge+2*(last-first)*math.tan(math.pi/6)
    root_limits=(ox*si+lower_root[1]*co,ox*si+upper_root[1]*co)
    width=max(0.,min(spread,2*min(-max(limits[0],root_limits[0]),min(limits[1],root_limits[1])))) if limits else 0.
    g.update(width_nominal=spread,width_gusset=width,Ag_gusset=width*c.plate_t,
             An_gusset=(width-c.columns*g['dh_net'])*c.plate_t)
    return g

def stability_geometry(g):
    """Measured distances only. No support condition or buckling K is inferred."""
    width=g['width_gusset']
    distances=[g['first']+g['ox']/g['co']-q*g['si']/g['co'] for q in (-width/2,0.,width/2)]
    return dict(D_total=g['cope'],D_after_last=g['cope']-g['last'],
                G_lower=distances[0],G_axis=distances[1],G_upper=distances[2])

def stability_data(c,g=None):
    """Resolve selected local idealizations independently for brace and gusset."""
    g=geometry(c) if g is None else g;dims=stability_geometry(g);out={}
    choices={'brace':{'cope':('D total — ponta até retorno das mesas',dims['D_total']),
                      'after_last':('D livre — último parafuso até retorno das mesas',dims['D_after_last'])},
             'gusset':{'axis_to_first':('G eixo — mesa da coluna até primeira posição de parafusos',dims['G_axis'])}}
    for part in ('brace','gusset'):
        mode=c.stability_mode if part=='brace' else c.gusset_stability_mode
        if mode=='auto':
            L=dims['D_total'] if part=='brace' else dims['G_axis']
            K=AUTO_BRACE_K if part=='brace' else AUTO_GUSSET_K
            source=AUTO_BRACE_REFERENCE if part=='brace' else AUTO_GUSSET_REFERENCE
            out[part]=dict(mode='auto',Le=K*L,L=L,K=K,source=source)
        elif mode=='direct':
            out[part]=dict(mode='direct',Le=getattr(c,'Le_'+part),L=None,K=None,source='Le informado diretamente')
        else:
            source=getattr(c,'L_'+part+'_source')
            label,L=choices[part].get(source,('L informado pelo projetista',getattr(c,'L_'+part)))
            K=getattr(c,'K_'+part)
            out[part]=dict(mode='k_l',Le=K*L,L=L,K=K,source=label)
    return out

def block_paths(c,g,component):
    """Explicit U and edge-L paths for an aligned rectangular bolt grid.

    Fractions refer to the uniform nominal axial bolt distribution only. For a
    single bolt column U paths are impossible; physical side-edge L paths remain.
    Cts=.5 is used as a conservative lower value for this nominal screen.
    """
    b=g['brace'];t=b['tw'] if component=='brace' else c.plate_t
    cut=g['last'] if component=='brace' else g['first']
    lv=g['last'] if component=='brace' else g['tip']-g['first']
    low,high=(-b['d']/2,b['d']/2) if component=='brace' else chord(g['polygon_sq'],cut)
    dn=g['dh_net'];out=[];qs=[(j-(c.columns-1)/2)*c.gauge for j in range(c.columns)]
    def add(label,planes,ant_width,fraction):
        agv=planes*lv*t;anv=planes*(lv-(c.rows-.5)*dn)*t;ant=ant_width*t
        out.append(dict(path=label,Agv=agv,Anv=anv,Ant=ant,fraction=fraction,Cts=.5))
    for j,q in enumerate(qs):
        add('L inferior '+str(j+1),1,q-low-(j+.5)*dn,(j+1)/c.columns)
        add('L superior '+str(j+1),1,high-q-(c.columns-j-.5)*dn,(c.columns-j)/c.columns)
        for k in range(j+1,c.columns):
            add('U '+str(j+1)+'–'+str(k+1),2,qs[k]-q-(k-j)*dn,(k-j+1)/c.columns)
    return out

def buckling_screen(width,t,Le,fy):
    """Solid equivalent rectangular strip; local plate constraints not inferred.

    Le is explicitly the largest effective flexural length in either direction.
    Warping is omitted from torsional Ne as a lower bound. This is a diagnostic,
    not validation of the equivalence of the variable plate to a prismatic bar.
    """
    A=width*t;Iweak=width*t**3/12;Istrong=t*width**3/12
    wide,thin=max(width,t),min(width,t)
    series=sum(math.tanh(n*math.pi*wide/(2*thin))/n**5 for n in range(1,200,2))
    J=wide*thin**3/3*(1-192*thin*series/(math.pi**5*wide))
    Ne=min(math.pi**2*E*Iweak/Le**2,math.pi**2*E*Istrong/Le**2,G*J/((Iweak+Istrong)/A))
    lam2=A*fy/Ne;chi=.658**lam2 if lam2<=2.25 else .877/lam2
    return dict(Ne=Ne,chi=chi,lambda0=math.sqrt(lam2),capacity=chi*A*fy/GA1,Le=Le,
                note='Seção retangular equivalente; Le definido pelo projetista, com vínculos e método identificados.')

def evaluate(c):
    out=dict(revision=REVISION,inputs=asdict(c),checks=[],warnings=[],errors=[],pending=[],details={},status='INVALID_INPUT')
    errors=input_errors(c)
    if errors:out['errors']=errors;return out
    g=geometry(c);out['geometry']=g
    if g['root_length']<=0 or min(g['polygon'][1][0],g['polygon'][2][0])<=0:
        out['errors'].append('Contorno do gusset inválido para a inclinação e as margens informadas.');return out
    b=g['brace'];col=g['column'];mb=STEELS[c.brace_steel];mg=STEELS[c.plate_steel];mc=STEELS[c.column_steel]
    out['details']['stability']=stability_data(c,g)
    for name,steel,t,kind in [('Diagonal',mb,b['tf'],'profile'),('Coluna',mc,col['tf'],'profile'),('Gusset',mg,c.plate_t,'plate')]:
        allowed=steel.rolled_allowed if kind=='profile' else steel.plate_allowed
        if not allowed or not getattr(steel,kind+'_min')<=t<=getattr(steel,kind+'_max'):
            out['errors'].append(name+': aço fora dos limites de produto/espessura do catálogo.')
    if out['errors']:return out
    def check(group,name,demand,capacity,unit,ref,case='',note='',extra=None):
        usable=capacity is not None and capacity>0 and math.isfinite(capacity)
        ratio=demand/capacity if usable else None
        row=dict(group=group,name=name,demand=demand,capacity=capacity,unit=unit,reference=ref,
                 case=case,utilization=ratio,status=('ATENDE' if ratio<=1+1e-9 else 'NÃO ATENDE') if usable else 'NÃO VERIFICADO',note=note)
        if extra:row.update(extra)
        out['checks'].append(row)
        if not usable:out['pending'].append(group+': '+name+' sem resistência válida para a geometria atual.')
    def pending(group,text):
        out['pending'].append(text)
        out['checks'].append(dict(group=group,name=text,demand=None,capacity=None,unit='',reference='',case='',utilization=None,status='NÃO VERIFICADO',note=''))
    dh=g['dh'];edge_min=EDGES[c.db]
    physical_web=min(c.brace_end,b['d']/2-(c.columns-1)*c.gauge/2)-dh/2
    physical_plate=min(edge_distance(g['polygon_sq'],p)-dh/2 for p in g['bolts'])
    nonoverlap=(c.rows<2 or c.pitch>dh) and (c.columns<2 or c.gauge>dh)
    web_valid=physical_web>0 and nonoverlap
    plate_valid=physical_plate>0 and nonoverlap
    out['details'].update(web_valid=web_valid,plate_valid=plate_valid)
    if not web_valid:out['warnings'].append('Furação atravessa a borda da diagonal ou os furos se sobrepõem; verificações dependentes não são válidas.')
    if not plate_valid:out['warnings'].append('Furação atravessa a borda do gusset ou os furos se sobrepõem; verificações dependentes não são válidas.')
    for name,spacing,count in [('longitudinal',c.pitch,c.rows),('transversal',c.gauge,c.columns)]:
        if count>1 and (spacing<2.7*c.db or spacing-dh<c.db):
            out['warnings'].append('Espaçamento '+name+' não atende ao mínimo de 2,7 diâmetros e/ou ao vão livre de um diâmetro (6.3.9).')
        elif count>1 and spacing<3*c.db:
            out['warnings'].append('Espaçamento '+name+' abaixo da preferência de 3 diâmetros; mínimos de 6.3.9 atendidos.')
    min_centres=min(physical_web,physical_plate)+dh/2
    if min_centres<edge_min:out['warnings'].append('Distância à borda inferior ao mínimo tabelado para borda cortada (6.3.11); conferir execução.')
    min_leg=3 if min(c.plate_t,col['tf'])<=6.3 else 5 if min(c.plate_t,col['tf'])<=12.5 else 6 if min(c.plate_t,col['tf'])<=19 else 8
    if c.weld_leg<min_leg:out['warnings'].append(f'Perna do filete inferior ao mínimo de {min_leg:g} mm para as espessuras (6.2.6.2.1).')
    max_leg=c.plate_t if c.plate_t<6.3 else c.plate_t-1.5
    if c.weld_leg>max_leg:out['warnings'].append('Filete ultrapassa o limite usual junto à borda da chapa; conferir detalhe de execução (6.2.6.2.2).')
    if g['root_length']<max(40.,4*c.weld_leg):out['warnings'].append('Comprimento do filete inferior a 40 mm ou a quatro vezes a perna; conferir redução do tamanho efetivo (6.2.6.2.3).')
    if c.tension_N>0 and c.compression_N>0 and not c.pretensioned:
        out['warnings'].append('Tração e compressão caracterizam reversão: confirmar parafusos de alta resistência com protensão inicial, mesmo em ligação por contato (6.1.11.1).')
    cases=[('Tração',max(c.tension_N,45000.) if c.tension_N>0 else 0.,1),
           ('Compressão',max(c.compression_N,45000.) if c.compression_N>0 else 0.,-1)]
    cases=[v for v in cases if v[1]>0]
    out['cases']=[dict(name=name,N=N,sign=sign) for name,N,sign in cases]
    if any(0<n<45000 for n in (c.tension_N,c.compression_N)):
        out['warnings'].append('NBR 6.1.5.2: esforço mínimo de verificação de 45 kN aplicado somente aos sentidos presentes. Os esforços de entrada foram preservados; não se trata de nova majoração de cargas.')
    if not cases:
        out['status']='NO_LOAD';out['warnings'].append('Informe pelo menos um esforço de cálculo maior que zero.');return out
    out['end_axis_criterion']=END_AXIS_CRITERION
    if g['width_gusset'] <= (c.columns-1)*c.gauge+dh:
        pending('Gusset','Faixa de Whitmore insuficiente para abranger a furação; revisar o contorno ou usar modelo específico.')
    bolt_R=(.45 if c.threads or c.bolt=='ASTM A307' else .56)*math.pi*c.db**2/4*BOLTS[c.bolt]/GA2
    if b['tw']+c.plate_t>5*c.db and not c.pretensioned:
        bolt_R*=max(0.,1-.01*(b['tw']+c.plate_t-5*c.db)/1.5) # 6.3.7
    out['details']['bolt_R']=bolt_R
    for label,N,sign in cases:
        force_per_bolt=N/g['n']
        if sign>0 and (c.rows-1)*c.pitch>950:
            force_per_bolt*=1.2
            out['warnings'].append('Grupo tracionado com mais de 950 mm: distribuição nominal amplificada em 20% nos parafusos e furos, por extensão conservadora de 6.3.8.')
        if web_valid and plate_valid:
            check('Parafusos','Cisalhamento nominal por parafuso',force_per_bolt,bolt_R,'N','6.3.3.2',label)
        else:pending('Parafusos','Cisalhamento do grupo: corrigir furação fisicamente inválida antes de usar a distribuição nominal.')
        for component,title,t,mat,valid,end in [('brace','Diagonal recortada',b['tw'],mb,web_valid,c.brace_end if sign>0 else 10.+c.gusset_end),
                                                ('gusset','Gusset',c.plate_t,mg,plate_valid,c.gusset_end if sign>0 else None)]:
            # Each hole uses the downstream real boundary in its force direction.
            direction=-sign if component=='brace' else sign
            capacities=[]
            if valid:
                for i in range(c.rows):
                    for j in range(c.columns):
                        s,q=g['bolts'][i*c.columns+j]
                        if direction<0:
                            free=s if component=='brace' else s-(q*g['si']-g['ox'])/g['co']
                            lc=c.pitch-dh if i>0 else free-dh/2
                        else:
                            # Coping shoulder is NOT a free end. For web compression
                            # use the guaranteed intact continuation to the shoulder.
                            free=g['cope']-s if component=='brace' else g['tip']-s
                            lc=c.pitch-dh if i<c.rows-1 else free-dh/2
                        capacities.append(min(1.2*max(0,lc)*t*mat.fu,2.4*c.db*t*mat.fu)/GA2)
                check('Parafusos','Pressão de contato — '+title,force_per_bolt,min(capacities),'N','6.3.3.3',label,
                      'Deformação em serviço limitada; rosca não altera esta resistência. Critério nominal por furo.')
            A=g['Ag_rec'] if component=='brace' else g['Ag_gusset']
            An=g['An_rec'] if component=='brace' else g['An_gusset']
            check(title,'Escoamento nominal da seção '+('remanescente' if component=='brace' else 'equivalente'),N,A*mat.fy/GA1,'N','6.5.3 / 6.5.4',label,
                  'Sem crédito dos raios remanescentes.' if component=='brace' else 'Faixa simétrica limitada pelo contorno; modelo parcial.')
            if sign>0 and valid:
                check(title,'Ruptura nominal da seção líquida',N,An*mat.fu/GA2 if An>0 else None,'N','5.2.3–5.2.5 / 6.5.3',label,
                      'Ct=1 da faixa plana conectada; não representa a verificação global do W.')
                paths=block_paths(c,g,component)
                qualified=[p for p in paths if min(p['Agv'],p['Anv'],p['Ant'])>0]
                if len(qualified)!=len(paths):pending(title,'Caminhos de rasgamento com seção líquida não positiva; corrigir detalhamento.')
                if qualified:
                    for p in qualified:p['capacity']=min(.6*mat.fu*p['Anv']+.5*mat.fu*p['Ant'],.6*mat.fy*p['Agv']+.5*mat.fu*p['Ant'])/GA2
                    governing=max(qualified,key=lambda p:N*p['fraction']/p['capacity'])
                    check(title,'Colapso por rasgamento nominal',N*governing['fraction'],governing['capacity'],'N','6.5.6',label,
                          governing['path']+'; Cts=0,5; parcela do grupo contida no caminho.',extra={'path':governing})
                    out['details'][component+'_blocks']=qualified
            if sign<0:
                stability=out['details']['stability'][component];Le=stability['Le']
                width=b['d'] if component=='brace' else g['width_gusset']
                if Le>0 and width>0 and (stability['mode']=='auto' or c.stability_source.strip()):
                    screen=buckling_screen(width,t,Le,mat.fy)
                    if stability['mode']=='auto':
                        screen['note']='Seção retangular equivalente; '+stability['source']
                    screen.update(input_method=stability)
                    check(title,'Estabilidade em compressão',N,screen['capacity'],'N','5.3 / 6.5.4; faixa equivalente',label,screen['note'],extra={'buckling':screen})
                else:
                    pending(title,'Estabilidade em compressão do '+('trecho recortado' if component=='brace' else 'gusset')+': informar '+('Le' if stability['mode']=='direct' else 'L e K positivos')+' e a referência dos vínculos/método.')
        L=g['root_length'];yc=(g['root_y0']+g['root_y1'])/2
        H=sign*N*g['co'];V=sign*N*g['si'];M=sign*N*(g['ox']*g['si']+yc*g['co'])
        qx=[H/L+6*M/L**2,H/L-6*M/L**2];qy=V/L
        demand=max(math.hypot(q,qy) for q in qx)
        leg=min(c.weld_leg,L/4)
        weld_R=2*(leg/math.sqrt(2))*.6*c.fw/GW2
        check('Soldas','Grupo de dois filetes — máximo nominal',demand,weld_R,'N/mm','6.2.5 / Tabela 9',label,'Grupo elástico no plano; momento real da raiz conservado.')
        for title,t,mat in [('Gusset',c.plate_t,mg),('Coluna',col['tf'],mc)]:
            vm=max(math.sqrt(q*q+3*qy*qy)/t for q in qx)
            check(title,'Escoamento elástico junto à solda',vm,mat.fy/GA1,'MPa','6.5; critério elástico de von Mises',label)
            check(title,'Ruptura nominal por cisalhamento junto à solda',abs(qy)/t,.6*mat.fu/GA2,'MPa','6.5.5',label)
            if max(qx)>0:check(title,'Ruptura nominal por tração junto à solda',max(qx)/t,mat.fu/GA2,'MPa','6.5.3',label)
        Ft=max(0.,max(qx))*L;Fc=max(0.,-min(qx))*L
        k=(col['d']-col['clear'])/2;spread=5 if c.column_end>col['d'] else 2.5
        check('Coluna','Escoamento local da alma — envelope',max(Ft,Fc),1.1*(spread*k+L)*col['tw']*mc.fy/GA1,'N','5.7.3',label,'Força equivalente = maior intensidade normal × comprimento da raiz; posição de extremidade explícita.')
        if Ft>0 and c.plate_t+2*c.weld_leg>=.15*col['bf']:
            factor=.5 if c.column_end<10*col['tf'] else 1.
            check('Coluna','Flexão local da mesa — envelope',Ft,factor*6.25*col['tf']**2*mc.fy/GA1,'N','5.7.2',label)
        if Fc>0:
            interior=c.column_end>=col['d']/2;ratio=L/col['d'];mult=3*ratio if interior or ratio<=.2 else 4*ratio-.2
            R=(.66 if interior else .33)*col['tw']**2*(1+mult*(col['tw']/col['tf'])**1.5)*math.sqrt(E*mc.fy*col['tf']/col['tw'])/GA1
            check('Coluna','Enrugamento da alma — envelope',Fc,R,'N','5.7.4',label)
            if not c.column_restrained or not c.stability_source.strip():
                pending('Coluna','Flambagem lateral da alma (5.7.5): informar contenção relativa entre as mesas e sua referência; estabilidade global permanece no Robot.')
        if sign>0 and min(qx)<-1e-8:
            pending('Gusset','Tração da diagonal produz região comprimida na raiz: exige avaliação específica de estabilidade do campo misto.')
        out['details'][label+'_root']=dict(H=H,V=V,M=M,qx=qx,qy=qy,L=L)
    # Preserve pending facts in every export; no escape hatch via a checkbox.
    out['pending']=list(dict.fromkeys(out['pending']));out['warnings']=list(dict.fromkeys(out['warnings']))
    out['status']='FAIL' if any(r['status']=='NÃO ATENDE' for r in out['checks']) else 'PENDING' if out['pending'] else 'PASS_WITH_WARNINGS' if out['warnings'] else 'PASS'
    out['max_utilization']=max((r['utilization'] for r in out['checks'] if r['utilization'] is not None),default=None)
    return out
