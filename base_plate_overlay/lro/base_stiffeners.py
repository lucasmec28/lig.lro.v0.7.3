"""Geometry explicitly confirmed by the user, 27 November 2026.

Two web-parallel ribs beyond the flange exterior faces; four flange-coplanar
ribs continuing the flange tips. No inference of a resistant load split.
Canonical dimensions are mm. x follows the web, y follows the flanges.
"""
from dataclasses import dataclass
import math
from .rib_washer_gap import clearance
from .models import STEELS,Issue,finite_real
from .display_precision import display_format

LAYOUTS={'none':'Sem enrijecedores','web':'Enrijecedores de alma',
         'flange':'Enrijecedores de mesa','both':'Enrijecedores de alma e mesa'}
NEW_LAYOUTS=('web','flange','both')
LATERAL_JOINT = 'Solda de topo de penetração total entre a nervura lateral e a mesa do pilar.'
FAMILY_FIELDS={
    'web':('stiffener_t','stiffener_height','stiffener_flat'),
    'flange':('flange_stiffener_t','flange_stiffener_height','flange_stiffener_flat'),
}
SCOPE_NOTE=('Geometria das nervuras conforme o detalhe definido. As verificações NBR da '
            'placa sem nervuras permanecem como referência; não dimensionam as nervuras, '
            'suas soldas ou a distribuição de esforços da base enrijecida.')

def families(c):
    return tuple(k for k in FAMILY_FIELDS if c.stiffener_detail in (k,'both'))

def signature(c):
    """Only active dimensions; no invalidation by hidden, inactive UI drafts."""
    if c.stiffener_detail not in NEW_LAYOUTS:return None
    data = {'layout':c.stiffener_detail,**{f:getattr(c,f) for k in families(c) for f in FAMILY_FIELDS[k]}}
    if c.rib_fillet_leg is not None:
        data['rib_fillet_leg'] = c.rib_fillet_leg
    return data

def lateral_joint(c):
    """Centered coplanar plates share one rectangular fused section per rib."""
    if 'flange' not in families(c):
        return None
    t = min(c.flange_stiffener_t, c.column.tf)
    h = c.flange_stiffener_height
    if not all(finite_real(v) and v > 0 for v in (t,h)):
        return None
    return dict(type='CJP', length_mm=h, thickness_mm=t, section_area_mm2=h*t)


def suggested_thickness(member_thickness):
    from .base_plate import STOCK
    if not finite_real(member_thickness) or member_thickness<=0:return None
    return next((t for t in sorted(set(STOCK.values())) if t>member_thickness),None)

def projection(c,family):
    if family=='web':return (c.L-c.column.d)/2
    if family=='flange':return (c.B-c.column.bf)/2
    raise ValueError('Família de nervuras não reconhecida.')

def outline(length,height,flat):
    """Equal flats at the top root and at the bottom toe, then one chamfer."""
    if any(not finite_real(v) for v in (length,height,flat)):
        raise ValueError('Dimensões da nervura devem ser finitas.')
    if min(length,height)<=0 or not 0<=flat<min(length,height):
        raise ValueError('O trecho reto deve ser menor que a largura e a altura da nervura.')
    return ((0.,0.),(length,0.),(length,flat),(flat,height),(0.,height))

@dataclass(frozen=True)
class Rib:
    id:str
    family:str
    x:float
    y:float
    ux:float
    uy:float
    length:float
    height:float
    thickness:float
    flat:float

    @property
    def tip(self):return (self.x+self.ux*self.length,self.y+self.uy*self.length)
    @property
    def plan_box(self):
        xx,yy=self.tip;t=self.thickness/2
        return (min(self.x,xx)-abs(self.uy)*t,max(self.x,xx)+abs(self.uy)*t,
                min(self.y,yy)-abs(self.ux)*t,max(self.y,yy)+abs(self.ux)*t)
    @property
    def valid_outline(self):
        try:outline(self.length,self.height,self.flat);return self.thickness>0
        except ValueError:return False
    @property
    def profile(self):return outline(self.length,self.height,self.flat)

def ribs(c):
    result=[];p=c.column
    for family in families(c):
        t,h,f=(getattr(c,k) for k in FAMILY_FIELDS[family]);b=projection(c,family)
        if family=='web':
            for sx in (-1,1):
                result.append(Rib('NA'+('1' if sx<0 else '2'),family,sx*p.d/2,0.,sx,0.,b,h,t,f))
        else:
            for i,(sx,sy) in enumerate(((sx,sy) for sx in (-1,1) for sy in (-1,1)),1):
                result.append(Rib('NM'+str(i),family,sx*(p.d-p.tf)/2,sy*p.bf/2,0.,sy,b,h,t,f))
    return result

def closest_washer_to_weld(c):
    from .base_plate_details import fixed_base_washer_geometry
    if not families(c) or not finite_real(c.rib_fillet_leg) or c.rib_fillet_leg <= 0:
        return None
    side = fixed_base_washer_geometry(c)['side']
    return min(((clearance(rib, c.rib_fillet_leg, side, x, y), rib.id, i)
                for rib in ribs(c) if rib.valid_outline
                for i, (x, y) in enumerate(c.anchor_coordinates, 1)), default=None)


def geometry_issues(c):
    """Do not block independent unreinforced reference checks or erase inputs."""
    if c.stiffener_detail not in NEW_LAYOUTS:return []
    out=[]
    for family in families(c):
        label='alma' if family=='web' else 'mesa'
        t,h,f=(getattr(c,k) for k in FAMILY_FIELDS[family]);b=projection(c,family)
        if min(t,h)<=0:
            out.append(Issue('pending',f'Informe espessura e altura positivas dos enrijecedores de {label}.',
                             'Dimensões do detalhe',origin='stiffener_geometry'))
        if b<=0:
            out.append(Issue('interference',f'Sem espaço para os enrijecedores de {label} entre o perfil e a borda da placa.',
                             'Geometria real',origin='stiffener_geometry'))
        if f<0 or (b>0 and f>=b) or (h>0 and f>=h):
            out.append(Issue('interference',f'Enrijecedores de {label}: trecho reto {f:g} mm deve ser menor que a largura {b:g} mm e a altura {h:g} mm.',
                             'Contorno informado',origin='stiffener_geometry'))
    from .base_plate_details import fixed_base_washer_geometry
    washer=fixed_base_washer_geometry(c)
    for rib in ribs(c):
        if min(rib.length,rib.thickness)<=0:continue
        box=rib.plan_box
        if box[0]<-c.L/2-1e-8 or box[1]>c.L/2+1e-8 or box[2]<-c.B/2-1e-8 or box[3]>c.B/2+1e-8:
            out.append(Issue('interference',f'Nervura {rib.id}: espessura/projeção ultrapassa o contorno da placa.',
                             'Geometria real',origin='stiffener_geometry'))
        for i,(x,y) in enumerate(c.anchor_coordinates,1):
            dx=max(box[0]-x,0.,x-box[1]);dy=max(box[2]-y,0.,y-box[3])
            distance=math.hypot(dx,dy)
            hit=('chumbador' if distance<=c.db/2+1e-9 else
                 'furo da placa' if distance<=washer['plate_hole']/2+1e-9 else None)
            half=washer['side']/2
            if hit is None and min(box[1],x+half)>=max(box[0],x-half)-1e-9 and min(box[3],y+half)>=max(box[2],y-half)-1e-9:
                hit='arruela superior'
            if hit is None and finite_real(c.rib_fillet_leg) and c.rib_fillet_leg > 0:
                gap = clearance(rib, c.rib_fillet_leg, washer['side'], x, y)
                if gap <= 1e-9:
                    out.append(Issue('interference',
                                     f'Filete da nervura {rib.id} toca ou intercepta a arruela superior A{i}. '
                                     f'Folga em planta: {display_format(gap,".2f")} mm.',
                                     'Contorno da arruela e pé dos cordões',origin='stiffener_geometry'))
            if hit:
                out.append(Issue('interference',f'Nervura {rib.id} toca ou intercepta {hit} A{i}. As dimensões e posições foram preservadas; reveja o arranjo.',
                                 'Interseção dos contornos reais em planta',origin='stiffener_geometry'))
    return out

def input_rows(c):
    rows=[]
    for family in families(c):
        t,h,f=(getattr(c,k) for k in FAMILY_FIELDS[family]);b=projection(c,family)
        label='alma' if family=='web' else 'mesa';n=2 if family=='web' else 4
        rows.append((f'Enrijecedores de {label}',f'{n} peças; t={display_format(t,"g")}; h={display_format(h,"g")}; b={display_format(b,"g")}; p={display_format(f,"g")} mm',
                     'b até a borda; p no topo e na ponta.'))
    if families(c):
        from .base_plate_details import fillet_dimensions
        dims = ""
        if c.rib_fillet_leg is not None and finite_real(c.rib_fillet_leg) and c.rib_fillet_leg > 0:
            throat = fillet_dimensions(c.rib_fillet_leg, "leg")["throat"]
            dims = f"perna z={display_format(c.rib_fillet_leg,'g')} mm, garganta a={display_format(throat,'.2f')} mm"
        note = "Um cordão de cada lado da nervura nas juntas em T com a placa"
        if "web" in families(c):
            note += " e entre a nervura central e a mesa da coluna"
        rows.append(("Filetes das nervuras", "Dois filetes contínuos, " + (dims or "perna a definir"), note + "."))
        if "flange" in families(c):
            joint = lateral_joint(c)
            section = "" if joint is None else (
                f" Seção geométrica por junta: {display_format(joint['length_mm'],'g')} × "
                f"{display_format(joint['thickness_mm'],'g')} mm.")
            rows.append(("Nervuras laterais · junta com a mesa", LATERAL_JOINT, "Uma seção por nervura."+section))
        if c.rib_steel in STEELS:
            rows.append(("Aço dos enrijecedores", c.rib_steel,
                         f"fy = {display_format(STEELS[c.rib_steel].fy,'g')} MPa."))
        if finite_real(c.rib_weld_fu):
            rows.append(("Metal de solda dos filetes das nervuras",
                         f"fw = {display_format(c.rib_weld_fu,'g')} MPa", "Resistência mínima especificada."))
        if "flange" in families(c) and c.column_weld.column_steel in STEELS:
            grade = c.column_weld.column_steel
            rows.append(("Metal-base da mesa na junta lateral", grade,
                         f"fy = {display_format(STEELS[grade].fy,'g')} MPa."))
        nearest = closest_washer_to_weld(c)
        if nearest is not None:
            gap, rib, anchor = nearest
            rows.append(("Menor folga em planta · nervura com filetes e arruela",
                         f"{display_format(gap,'.2f')} mm ({rib} / A{anchor})",
                         "Valor negativo indica sobreposição. Conferir a folga de montagem do projeto."))
    return rows

def description(c):
    if c.stiffener_detail in LAYOUTS:
        return LAYOUTS[c.stiffener_detail]+(' — '+'; '.join(v for _,v,_ in input_rows(c)) if families(c) else '')
    return (f'Detalhe anterior: 2 nervuras no plano da alma, uma além de cada mesa; '
            f'b={display_format(c.stiffener_length,"g")}; h={display_format(c.stiffener_height,"g")}; t={display_format(c.stiffener_t,"g")} mm')
