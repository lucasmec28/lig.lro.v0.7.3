"""CalculiX 2.24 explicit contact formulations and consistent section loading."""
from pathlib import Path
import math
import numpy as np

# CCX tetrahedron face order. Only corners identify a face; mid-side nodes are
# retained for integration and boundary conditions, never discarded.
TET_FACES=((0,1,2),(0,3,1),(1,3,2),(2,3,0))


def restored(model):
    return ({int(k):np.asarray(v,dtype=float) for k,v in model['nodes'].items()},
            {int(k):v for k,v in model['elements'].items()})


def section_loads(model):
    """Consistent quadratic nodal forces integrating the prescribed N, M, V.

    Degree-three triangle integration is exact for N_i times linear traction.
    The moment is transported from the plate top to the model top before any
    distribution. The return includes equilibrium independently recomputed
    from nodal forces and coordinates.
    """
    nodes,_=restored(model)
    b=model['input']['base']['connection'];p=b['column']
    d,bf,tw,tf=(p[n] for n in ('d','bf','tw','tf'))
    area=2*bf*tf+(d-2*tf)*tw
    iy=2*(bf*tf**3/12+bf*tf*((d-tf)/2)**2)+tw*(d-2*tf)**3/12
    height=5*d
    fx,fz,my=b['V'],-b['N'],b['M']-b['V']*height
    loads={}
    quadrature=[((1/3,1/3,1/3),-27/48),
                ((.6,.2,.2),25/48),((.2,.6,.2),25/48),((.2,.2,.6),25/48)]
    integrated_area=0.
    for ids in model['faces']['COLUMN_TOP']:
        xyz=np.array([nodes[n] for n in ids])
        a=np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))/2
        integrated_area+=a
        for (l1,l2,l3),w in quadrature:
            shape=np.array([l1*(2*l1-1),l2*(2*l2-1),l3*(2*l3-1),4*l1*l2,4*l2*l3,4*l3*l1])
            x=float(shape@xyz[:,0])
            traction=np.array([fx/area,0.,fz/area-my*x/iy])
            for n,ni in zip(ids,shape):loads[n]=loads.get(n,np.zeros(3))+a*w*ni*traction
    force=sum(loads.values(),start=np.zeros(3))
    moment=sum((np.cross(nodes[n]-np.array([0.,0.,b['tp']]),v) for n,v in loads.items()),start=np.zeros(3))
    fraction=.5 if model.get('symmetry_y') else 1.
    target_f=fraction*np.array([b['V'],0.,-b['N']]);target_m=fraction*np.array([0.,b['M'],0.])
    if not math.isclose(integrated_area,area*fraction,rel_tol=1e-9):
        raise ValueError('A superfície carregada não corresponde à seção W informada.')
    if not np.allclose(force,target_f,rtol=1e-9,atol=max(1.,np.linalg.norm(target_f))*1e-10):
        raise ValueError('Forças nodais não equilibram a entrada.')
    compared_m=moment.copy()
    if model.get('symmetry_y'):compared_m[[0,2]]=0. # Antisymmetric moments cancel in mirrored half.
    if not np.allclose(compared_m,target_m,rtol=1e-9,atol=max(1.,np.linalg.norm(target_m))*1e-9):
        raise ValueError('Momentos nodais não equilibram a entrada.')
    return loads,{'force':force.tolist(),'moment_at_plate_top':moment.tolist(),
                  'loaded_area':integrated_area,'top_moment':my}


def write(model,directory,*,linear_solver='SPOOLES',contact_method='mortar',normal_penalty=None,max_load_increment=.25):
    if isinstance(max_load_increment, bool) or not isinstance(max_load_increment, (int,float)) or not math.isfinite(max_load_increment) or not 1e-6 <= max_load_increment <= 1.:
        raise ValueError('Maximum load increment must be between 1e-6 and 1')
    if model.get('connection_type')=='base_fixed_contact_preparation':
        raise ValueError('A montagem com porca de nivelamento e contato haste–furo ainda não está implementada neste solver histórico.')
    current=model.get('formulation')=='frictionless_leveling_nut_contact_v1'
    if model.get('formulation') is not None and not current:
        raise ValueError('Formulação de contato desconhecida.')
    if linear_solver not in ('SPOOLES','PARDISO','ITERATIVE CHOLESKY','ITERATIVE SCALING'):
        raise ValueError('Solver linear não reconhecido pelo adaptador.')
    if contact_method not in ('mortar','penalty'):
        raise ValueError('Método de contato não reconhecido pelo adaptador.')
    if normal_penalty is not None and (isinstance(normal_penalty,bool) or not math.isfinite(normal_penalty) or normal_penalty<=0):
        raise ValueError('Rigidez numérica normal deve ser positiva e finita, em N/mm³.')
    if normal_penalty is not None and contact_method!='penalty':
        raise ValueError('Rigidez de penalização exige contato por penalização.')
    if not current and normal_penalty is not None:
        raise ValueError('A rigidez explícita pertence ao adaptador atual; não será ignorada pelo modelo histórico.')
    if current and contact_method=='penalty' and normal_penalty is None:
        raise ValueError('A montagem atual exige rigidez de penalização explícita.')
    if current and contact_method=='mortar':
        raise ValueError('mortar incompatível com as interseções de contato desta montagem; use penalização explícita.')
    if current and any(p['initial_clearance'] is not None for p in model['contact_pairs']):
        raise ValueError('Deslocamento virtual radial legado foi rejeitado; regerar a malha com o furo elástico ajustado autorizado.')
    if current and model['assembly']['shear_path']=='anchor_bearing':
        if model.get('elastic_hole_geometry',{}).get('mode')!='fitted_to_modeled_rod':
            raise ValueError('Contato pelos chumbadores exige a geometria elástica ajustada e o furo físico declarado separadamente.')
    if contact_method=='mortar' and linear_solver!='SPOOLES':
        raise ValueError('Este adaptador usa SPOOLES com mortar; variantes iterativas não foram validadas.')
    contact_type='MORTAR' if contact_method=='mortar' else 'SURFACE TO SURFACE'
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    nodes,elems=restored(model)
    b=model['input']['base']['connection'];c=model['input']['local'];a=model['assembly']
    anchors=sorted((n for n in model['sets'] if n.startswith('A') and n[1:].isdigit()),key=lambda n:int(n[1:]))
    face_map={}
    for eid,nn in elems.items():
        for side,ii in enumerate(TET_FACES,1):
            key=tuple(sorted(nn[j] for j in ii))
            face_map.setdefault(key,[]).append((eid,side))
    owners = {}
    if model.get('solid_rib_fillets'):
        for pair in model['contact_pairs']:
            if pair['slave'].startswith(('NA','NM')):
                for surface in (pair['slave'],pair['master']):
                    group=surface.split('_')[0]
                    owners[surface]=set(model['sets'][group])
    def surface_entries(name):
        rows=[]
        for nn in model['faces'][name]:
            refs=face_map.get(tuple(sorted(nn[:3])),[])
            if name=='PLATE_TOP' and len(refs)==2:
                # Footprint of the welded column/ribs is not exposed contact.
                continue
            if len(refs)>1 and name in owners:
                # A seat triangle at a bonded perimeter can share the three
                # corner IDs while having separate quadratic midside nodes.
                refs=[r for r in refs if r[0] in owners[name]]
            if len(refs)!=1:raise ValueError(name+': interface deve ser uma face externa única.')
            rows.append(refs[0])
        return rows
    lines=['*HEADING','LRO base CFE development; N, mm, MPa; NOT qualified for design',
           '*NODE,NSET=ALL_NODES']
    lines.extend(f'{n},'+','.join(f'{v:.12g}' for v in xyz) for n,xyz in nodes.items())
    lines.append('*ELEMENT,TYPE=C3D10,ELSET=ALL_ELEMENTS')
    lines.extend(f'{eid},'+','.join(map(str,nn)) for eid,nn in elems.items())
    def elset(name,ids):
        lines.append('*ELSET,ELSET='+name)
        for i in range(0,len(ids),16):lines.append(','.join(map(str,ids[i:i+16])))
    for name,ids in model['sets'].items():elset(name,ids)
    cement=set(model['sets']['GROUT'])|set(model['sets']['FOOTING'])
    elset('STEEL',sorted(set(elems)-cement))
    for name,prefix in (('STEEL','steel'),('FOOTING','concrete'),('GROUT','grout')):
        lines.extend(['*MATERIAL,NAME='+name,'*ELASTIC',f'{c[prefix+"_E"]},{c[prefix+"_nu"]}',
                      f'*SOLID SECTION,ELSET={name},MATERIAL={name}'])
    for name in model['faces']:
        if name=='FIXED' or name.startswith('SYMMETRY_'):continue
        lines.append('*SURFACE,NAME='+name)
        lines.extend(f'{eid},S{side}' for eid,side in surface_entries(name))
    if not a['washer_welded']:
        lines.append('*SURFACE,NAME=WASHERS_BOTTOM')
        for name in anchors:
            lines.extend(f'{eid},S{side}' for eid,side in surface_entries(name+'_WASHER_BOTTOM'))
    fixed=sorted({n for nn in model['faces']['FIXED'] for n in nn})
    lines.append('*NSET,NSET=FIXED')
    for i in range(0,len(fixed),16):lines.append(','.join(map(str,fixed[i:i+16])))
    lines.extend(['*BOUNDARY','FIXED,1,3'])
    if model.get('symmetry_y'):
        slave_nodes={n for name in anchors for face in model['faces'][name+'_BOTTOM'] for n in face}
        sym=sorted({n for name,faces in model['faces'].items() if name.startswith('SYMMETRY_')
                    for face in faces for n in face}-slave_nodes-set(fixed))
        lines.append('*NSET,NSET=SYMMETRY')
        for i in range(0,len(sym),16):lines.append(','.join(map(str,sym[i:i+16])))
        lines.extend(['*BOUNDARY','SYMMETRY,2,2'])
    for name in anchors:
        if current:
            # These faces were imprinted together and have coincident nodes.
            # Exact one-to-one equations avoid projection/interpolation at
            # the declared anchorage plane. Use face-to-face penalty contact:
            # mortar rejects these MPCs at quadratic contact edge nodes.
            bottom={n for f in model['faces'][name+'_BOTTOM'] for n in f}
            concrete={tuple(np.round(nodes[n],8)):n for f in model['faces'][name+'_CONCRETE'] for n in f}
            for n in sorted(bottom):
                other=concrete.get(tuple(np.round(nodes[n],8)))
                if other is None:raise ValueError('Ancoragem atual exige nós coincidentes, sem projeção automática.')
                for dof in (1,2,3):
                    lines.extend(['*EQUATION','2',f'{n},{dof},1.,{other},{dof},-1.'])
        else:lines.extend([f'*TIE,NAME={name}_ANCHORAGE,ADJUST=NO',f'{name}_BOTTOM,{name}_CONCRETE'])
    if current:
        if a['washer_welded'] or a['washer_friction']!=0 or a['shear_path'] not in ('anchor_bearing','shear_lug'):
            raise ValueError('Montagem atual incompatível com o caminho de cisalhamento declarado.')
        for i,pair in enumerate(model['contact_pairs'],1):
            slave,master=pair['slave'],pair['master']
            if not model['faces'].get(slave) or not model['faces'].get(master):
                raise ValueError('Par de contato vazio ou ausente.')
            lines.extend([f'*CONTACT PAIR,INTERACTION=CONTACT_{i},TYPE='+contact_type,
                          f'{slave},{master}',f'*SURFACE INTERACTION,NAME=CONTACT_{i}'])
            if contact_method=='penalty':
                lines.extend(['*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR',str(normal_penalty)])
    else:
        lines.extend(['*CONTACT PAIR,INTERACTION=PLATE_GROUT,TYPE='+contact_type,
                      'PLATE_BOTTOM,GROUT_TOP','*SURFACE INTERACTION,NAME=PLATE_GROUT'])
    # No behavior card for mortar: exact normal hard contact. CCX's HARD
    # penalty alternative is an approximation with its documented stiffness
    # default; its penetration must be checked, not relabeled as exact contact.
    if not current and contact_method=='penalty':lines.append('*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=HARD')
    if not current:lines.extend(['*FRICTION','0.45'])
    if not current and not a['washer_welded']:
        lines.extend(['*CONTACT PAIR,INTERACTION=WASHER_PLATE,TYPE='+contact_type,
                      'WASHERS_BOTTOM,PLATE_TOP'])
        lines.append('*SURFACE INTERACTION,NAME=WASHER_PLATE')
        if contact_method=='penalty':lines.append('*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=HARD')
        if a['washer_friction']>0:lines.extend(['*FRICTION',str(a['washer_friction'])])
    loads,balance=section_loads(model)
    # User supplies already combined design actions from Robot. The artificial
    # 5d loading segment must not introduce a second global P-delta moment.
    # Contact remains nonlinear, but the elastic distribution uses nominal
    # geometry (CCX *STEP documentation distinguishes these nonlinearities).
    # The authorized fitted mesh uses its actual coincident contact surfaces,
    # with no ramped geometric clearance offset.
    step = '.25,1.,1e-6,.25' if max_load_increment == .25 else f'{max_load_increment:.12g},1.,1e-6,{max_load_increment:.12g}'
    lines.extend(['*STEP,NLGEOM=NO,INC=100','*STATIC,SOLVER='+linear_solver,step,'*CLOAD'])
    for n,force in loads.items():
        for dof,val in enumerate(force,1):
            if abs(val)>1e-12:lines.append(f'{n},{dof},{val:.12g}')
    lines.extend(['*NODE FILE,OUTPUT=3D,FREQUENCY=999','U,RF',
                  '*EL FILE,OUTPUT=3D,FREQUENCY=999','S',
                  '*NODE PRINT,NSET=FIXED,TOTALS=YES,FREQUENCY=999','RF',
                  '*EL PRINT,ELSET=ALL_ELEMENTS,FREQUENCY=999','S',
                  '*CONTACT FILE,FREQUENCY=999','CDIS,CSTR'])
    if current and contact_method=='penalty':
        # CCX 2.24 prints integrated slave force and moment about the global
        # origin for face-to-face penalty contact (manual, *CONTACT PRINT).
        for pair in model['contact_pairs']:
            lines.extend([f"*CONTACT PRINT,SLAVE={pair['slave']},MASTER={pair['master']},FREQUENCY=999",'CF'])
    for name in [*(n+'_BOTTOM' for n in anchors),'PLATE_BOTTOM','COLUMN_TOP']:
        lines.extend([f'*SECTION PRINT,SURFACE={name},NAME={name},FREQUENCYF=999','SOF'])
    lines.append('*END STEP')
    (directory/'base.inp').write_text('\n'.join(lines)+'\n')
    return balance
