"""DG1 Appendix D continuum geometry, in N/mm/MPa.

Uses quadratic tetrahedra and preserves component/interface identities. Welded
interfaces share nodes; contact surfaces deliberately do not. No equal anchor
force allocation, calibrated foundation springs or Type 1 reactions are used.
This is development tooling, not a qualified design method.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import json
import math

import numpy as np


@dataclass(frozen=True)
class Assembly:
    """Explicit assembly data, including properties absent from LocalBase.

    A nut is represented by an elastic circular collar having the supplied net
    bearing area and height. This geometric idealization is recorded, not
    attributed to a measured hexagonal nut. The nut, rod and top washer are
    tied together, as in DG1 Table D-1. No tightening/preload is introduced.
    """
    plate_hole: float
    washer_hole: float
    nut_bearing_area: float
    nut_height: float
    washer_welded: bool
    washer_friction: float
    grout_length: float
    grout_width: float

    def validate(self, c):
        vals=(self.plate_hole,self.washer_hole,self.nut_bearing_area,
              self.nut_height,self.grout_length,self.grout_width)
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in vals):
            raise ValueError('Dimensões da montagem devem ser positivas e finitas.')
        if not c.db < self.plate_hole < c.anchor_washer_side:
            raise ValueError('Furo da placa incompatível com haste/arruela.')
        if not c.rod_pitch_diameter < self.washer_hole < c.anchor_washer_side:
            raise ValueError('Furo da arruela incompatível com haste/arruela.')
        nut_radius=math.sqrt(self.nut_bearing_area/math.pi+(self.washer_hole/2)**2)
        if 2*nut_radius>=c.anchor_washer_side:
            raise ValueError('A área de apoio da porca ultrapassa a arruela.')
        if type(self.washer_welded) is not bool:
            raise ValueError('Declare se a arruela superior é soldada.')
        if (isinstance(self.washer_friction,bool) or not isinstance(self.washer_friction,(int,float)) or
                not math.isfinite(self.washer_friction) or self.washer_friction<0):
            raise ValueError('Coeficiente de atrito da arruela inválido.')
        if self.grout_length<c.L or self.grout_width<c.B:
            raise ValueError('O graute deve conter a placa.')
        if (self.grout_length/2>min(-c.block_xmin,c.block_xmax) or
                self.grout_width/2>min(-c.block_ymin,c.block_ymax)):
            raise ValueError('O graute ultrapassa o bloco informado.')


@dataclass(frozen=True)
class ContactAssembly(Assembly):
    """Current frictionless assembly, with explicit equivalent nut geometry.

    Circular elastic collars are an ANALYSIS idealization, not hex-nut shop
    dimensions. Their bearing diameters, heights and provenance are required;
    no catalogue or project values are silently supplied. Lower collar bears
    directly on the plate, without a lower washer. It must bridge the REAL
    fabrication hole, regardless of the zero radial contact clearance.
    """
    lower_nut_diameter: float
    lower_nut_height: float
    hardware_reference: str
    shear_path: str

    def validate(self, c):
        super().validate(c)
        if self.shear_path not in ('anchor_bearing','shear_lug'):
            raise ValueError('Selecione contato haste–furo ou barra de cisalhamento.')
        if self.washer_welded or self.washer_friction!=0:
            raise ValueError('Montagem atual sem arruelas soldadas e sem crédito de atrito.')
        if not isinstance(self.hardware_reference,str) or not self.hardware_reference.strip():
            raise ValueError('Informe a referência das dimensões/idealização das porcas.')
        for value in (self.lower_nut_diameter,self.lower_nut_height):
            if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or value<=0:
                raise ValueError('Dimensões da porca inferior devem ser positivas e finitas.')
        if not math.isclose(self.plate_hole,c.plate_hole,abs_tol=1e-8):
            raise ValueError('O campo de furo físico da montagem deve preservar a entrada original.')
        if not self.plate_hole<self.lower_nut_diameter<=c.anchor_washer_side:
            raise ValueError('A face de apoio da porca inferior deve ultrapassar o furo real e caber no envelope informado.')
        if self.lower_nut_height>c.grout_t:
            raise ValueError('Porca inferior ultrapassa a camada de grout deste modelo.')
        if not math.isclose(self.grout_length,c.L) or not math.isclose(self.grout_width,c.B):
            raise ValueError('O topo do grout a 45° começa nas bordas da placa.')
        if (self.grout_length/2+c.grout_t>min(-c.block_xmin,c.block_xmax) or
                self.grout_width/2+c.grout_t>min(-c.block_ymin,c.block_ymax)):
            raise ValueError('O contorno inferior do grout a 45° ultrapassa o bloco.')
        if self.shear_path=='shear_lug':
            values=(c.lug_t,c.lug_bh,c.lug_bv)
            if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in values):
                raise ValueError('Informe dimensões positivas e finitas da barra de cisalhamento.')
            if c.lug_bv<=c.grout_t or c.lug_bv>=c.grout_t+c.block_h or c.lug_t>=c.L or c.lug_bh>=c.B:
                raise ValueError('Barra deve entrar no concreto e caber dentro da base/bloco.')
            for x,y in c.anchor_coordinates:
                dx=max(abs(x)-c.lug_t/2,0.);dy=max(abs(y)-c.lug_bh/2,0.)
                if math.hypot(dx,dy)<=self.lower_nut_diameter/2:
                    raise ValueError('Barra intercepta haste ou porca de nivelamento.')


def generate(c, assembly, directory, *, symmetry_y=False, mesh_factor=1., joint_size=None, far_scale=1., fillet_size=None,
             root_size=None, align_plate_sections=False, section_window=None, section_size=None, section_margin=None, vertical_tip_size=None, section_top_size=None):
    """Generate one full 3D mesh and an explicit, inspectable model manifest.

    No symmetry reduction is assumed. Upper washers may be welded or seated.
    The bottom of each pitch-diameter rod is tied to a circular surface in
    the actual concrete block; the shank has no bond to grout or concrete.
    """
    import gmsh
    if isinstance(mesh_factor,bool) or not isinstance(mesh_factor,(int,float)) or not math.isfinite(mesh_factor) or mesh_factor<=0:
        raise ValueError('Fator de malha deve ser positivo e finito.')
    if (not math.isfinite(far_scale) or far_scale < 1 or
            (joint_size is None and far_scale != 1) or
            (joint_size is not None and (not math.isfinite(joint_size) or joint_size <= 0))):
        raise ValueError('Invalid local or far-field mesh controls.')
    if root_size is not None and (fillet_size is None or not math.isfinite(root_size)
                                  or not 0 < root_size < fillet_size):
        raise ValueError('Root target must be positive and smaller than the surrounding weld target.')
    if vertical_tip_size is not None and (
            not isinstance(vertical_tip_size, (float,int)) or isinstance(vertical_tip_size, bool)
            or not math.isfinite(vertical_tip_size) or fillet_size is None or not 0 < vertical_tip_size < fillet_size
            or c.stiffener_detail not in ("web","both")):
        raise ValueError("A web-rib tip target must be positive and smaller than its surrounding solid-fillet target")
    if (section_size is None) != (section_window is None):
        raise ValueError("Select both the aligned plate window and its mesh size")
    if section_size is not None:
        if (not align_plate_sections or isinstance(section_size,bool)
                or not isinstance(section_size,(int,float)) or not math.isfinite(section_size)
                or section_size <= 0 or type(section_window) is not int or section_window not in range(11)):
            raise ValueError("Invalid size or index for a full-thickness plate window")
        from .section_study import plate_windows
        inputs=c.to_dict()
        window=list(plate_windows(inputs["base"]["connection"],inputs["local"]))[section_window]
    if section_top_size is not None and (
            isinstance(section_top_size, bool) or not isinstance(section_top_size, (int, float))
            or not math.isfinite(section_top_size) or section_size is None or not 0 < section_top_size < section_size):
        raise ValueError("The upper edge target must be positive and below the full-thickness section size")
    margins = section_margin if isinstance(section_margin, (list, tuple)) else ([] if section_margin is None else [section_margin])
    if margins and (section_size is None or any(
            isinstance(margin, bool) or not isinstance(margin, (int, float))
            or not math.isfinite(margin) or margin <= 0 for margin in margins)):
        raise ValueError("A fixed submodel boundary needs a positive margin and a sized plate window")
    errors=c.validate()
    if errors:raise ValueError('; '.join(errors))
    assembly.validate(c)
    current=isinstance(assembly,ContactAssembly)
    preparation=c.prepare_contact(assembly.shear_path) if current else None
    # User-authorized elastic idealization. Neither LocalBase nor the
    # fabrication Assembly.plate_hole is modified or passed back as a design hole.
    elastic_hole=(preparation['elastic_hole_geometry']['analysis_diameter_mm']
                  if current else assembly.plate_hole)
    if symmetry_y and not math.isclose(-c.block_ymin,c.block_ymax,rel_tol=1e-12):
        raise ValueError('A simetria exige bloco simétrico em relação ao plano da alma.')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    if gmsh.isInitialized():
        raise RuntimeError('Use um processo isolado para gerar cada malha.')
    # Regenerating this analysis invalidates its previous results even if the
    # new mesh later fails. Never leave a completed result beside a new mesh.
    for filename in ('model.msh','mesh.json','mesh_failure.log','mesh_failure.brep',
                     'base.inp','base.dat','base.frd','base.sta','base.cvg','solver.log',
                     'solver_result.json','diagnostics.json','interface_forces.json','local_sections.json'):
        (directory/filename).unlink(missing_ok=True)
    gmsh.initialize()
    gmsh.logger.start()
    try:
        gmsh.option.setNumber('General.Terminal',0)
        gmsh.option.setNumber('General.NumThreads',2)
        gmsh.model.add('base_cfe')
        occ=gmsh.model.occ
        p=c.column
        groups={}

        def fragment(names):
            old=[item for name in names for item in groups[name]]
            _,mapping=occ.fragment(old[:1],old[1:])
            k=0
            for name in names:
                mapped=[]
                for _ in groups[name]:mapped.extend(mapping[k]);k+=1
                groups[name]=list(dict.fromkeys(t for t in mapped if t[0]==3))

        def box(name,x,y,z,dx,dy,dz):
            groups[name]=[(3,occ.addBox(x,y,z,dx,dy,dz))]

        def cut_rods(name,start,end,radius):
            tools=[(3,occ.addCylinder(x,y,start,0,0,end-start,radius))
                   for x,y in c.anchor_coordinates]
            groups[name],_=occ.cut(groups[name],tools)

        if align_plate_sections:
            if not symmetry_y or not current or c.stiffener_detail != 'both' or fillet_size is None:
                raise ValueError('Aligned plate windows require the symmetric stiffened contact benchmark')
            from itertools import pairwise
            xcuts=sorted({-c.L/2,c.L/2,-p.d/2,p.d/2,-p.d/2+p.tf,p.d/2-p.tf})
            ycuts=sorted({-c.B/2,c.B/2,-p.bf/2,p.bf/2,-c.stiffener_t/2,c.stiffener_t/2,0.})
            if (xcuts[0],xcuts[-1],ycuts[0],ycuts[-1])!=(-c.L/2,c.L/2,-c.B/2,c.B/2):
                raise ValueError('The plate must enclose all physical section windows')
            groups['PLATE']=[(3,occ.addBox(x,y,0,x1-x,y1-y,c.tp))
                             for x,x1 in pairwise(xcuts) for y,y1 in pairwise(ycuts)]
        else:
            box('PLATE',-c.L/2,-c.B/2,0,c.L,c.B,c.tp)
        cut_rods('PLATE',0,c.tp,elastic_hole/2)
        box('FLANGE1',-p.d/2,-p.bf/2,c.tp,p.tf,p.bf,c.column_height)
        box('FLANGE2',p.d/2-p.tf,-p.bf/2,c.tp,p.tf,p.bf,c.column_height)
        box('WEB',-p.d/2+p.tf,-p.tw/2,c.tp,p.d-2*p.tf,p.tw,c.column_height)
        from lro.base_stiffeners import ribs
        stiffeners = ribs(c)
        solid_fillets = fillet_size is not None
        if solid_fillets:
            from .global_fillets import add_fillets, washer_gap, weld_name
            leg = c.base.rib_fillet_leg
            if (not current or not stiffeners or leg is None or not math.isfinite(leg) or leg <= 0
                    or not math.isfinite(fillet_size) or fillet_size <= 0):
                raise ValueError('Explicit fillets require a contact assembly, ribs, leg and positive mesh target')
            for rib in stiffeners:
                if washer_gap(c, rib, leg) <= 0:
                    raise ValueError('Upper washer intersects the fillet footprint of '+rib.id)
        for rib in stiffeners:
            # Extrude the confirmed five-sided outline through its thickness.
            vx,vy=-rib.uy,rib.ux
            points=[occ.addPoint(rib.x+u*rib.ux-vx*rib.thickness/2,
                                 rib.y+u*rib.uy-vy*rib.thickness/2,c.tp+h)
                    for u,h in rib.profile]
            lines=[occ.addLine(points[i],points[(i+1)%len(points)]) for i in range(len(points))]
            face=occ.addPlaneSurface([occ.addCurveLoop(lines)])
            ext=occ.extrude([(2,face)],vx*rib.thickness,vy*rib.thickness,0)
            groups[rib.id]=[(dim,tag) for dim,tag in ext if dim==3]
            if solid_fillets:
                add_fillets(occ, groups, rib, c.tp, leg)
        if current and assembly.shear_path=='shear_lug':
            box('LUG',-c.lug_t/2,-c.lug_bh/2,-c.lug_bv,c.lug_t,c.lug_bh,c.lug_bv)
        steel_names=list(groups)
        rod_r=c.rod_pitch_diameter/2
        nut_r=math.sqrt(assembly.nut_bearing_area/math.pi+(assembly.washer_hole/2)**2)
        for i,(x,y) in enumerate(c.anchor_coordinates,1):
            name=f'A{i}'
            levels=([c.anchor_bottom_z,-c.grout_t,-assembly.lower_nut_height,0.,c.tp,c.washer_top_z,
                     c.washer_top_z+assembly.nut_height] if current else
                    [c.anchor_bottom_z,c.washer_top_z+assembly.nut_height])
            levels=sorted(set(levels))
            groups[name]=[(3,occ.addCylinder(x,y,za,0,0,zb-za,rod_r)) for za,zb in zip(levels,levels[1:])]
            box(name+'_WASHER',x-c.anchor_washer_side/2,y-c.anchor_washer_side/2,
                c.tp,c.anchor_washer_side,c.anchor_washer_side,c.anchor_washer_t)
            hole=(3,occ.addCylinder(x,y,c.tp,0,0,c.anchor_washer_t,assembly.washer_hole/2))
            groups[name+'_WASHER'],_=occ.cut(groups[name+'_WASHER'],[hole])
            # Elastic equivalent collar, welded/tied only within this assembly.
            groups[name+'_NUT']=[(3,occ.addCylinder(x,y,c.washer_top_z,0,0,assembly.nut_height,nut_r))]
            names=[name,name+'_WASHER',name+'_NUT']
            if current:
                bore=(3,occ.addCylinder(x,y,c.washer_top_z,0,0,assembly.nut_height,rod_r))
                groups[name+'_NUT'],_=occ.cut(groups[name+'_NUT'],[bore])
                groups[name+'_LOWER_NUT']=[(3,occ.addCylinder(x,y,-assembly.lower_nut_height,0,0,
                                                           assembly.lower_nut_height,assembly.lower_nut_diameter/2))]
                bore=(3,occ.addCylinder(x,y,-assembly.lower_nut_height,0,0,assembly.lower_nut_height,rod_r))
                groups[name+'_LOWER_NUT'],_=occ.cut(groups[name+'_LOWER_NUT'],[bore])
                names.append(name+'_LOWER_NUT')
            if assembly.washer_welded:steel_names.extend(names)
            else:fragment(names)

        # Fragmenting (not just concatenating) creates a conforming welded mesh
        # while keeping each component separately addressable for stress cuts.
        fragment(steel_names)

        if current:
            wires=[]
            for zz,extra in ((-c.grout_t,c.grout_t),(0.,0.)):
                xx,yy=c.L/2+extra,c.B/2+extra
                pts=[occ.addPoint(x,y,zz) for x,y in ((-xx,-yy),(xx,-yy),(xx,yy),(-xx,yy))]
                wires.append(occ.addWire([occ.addLine(pts[j],pts[(j+1)%4]) for j in range(4)]))
            groups['GROUT']=occ.addThruSections(wires,makeSolid=True,makeRuled=True)
        else:
            box('GROUT',-assembly.grout_length/2,-assembly.grout_width/2,-c.grout_t,
                assembly.grout_length,assembly.grout_width,c.grout_t)
        cut_rods('GROUT',-c.grout_t,0,rod_r)
        if current:
            cut_rods('GROUT',-assembly.lower_nut_height,0,assembly.lower_nut_diameter/2)
        box('FOOTING',c.block_xmin,c.block_ymin,c.footing_bottom_z,
            c.block_xmax-c.block_xmin,c.block_ymax-c.block_ymin,c.block_h)
        cut_rods('FOOTING',c.anchor_bottom_z,-c.grout_t,rod_r)
        if current and assembly.shear_path=='shear_lug':
            for name in ('GROUT','FOOTING'):
                tool=occ.copy(groups['LUG'])
                groups[name],_=occ.cut(groups[name],tool)
        _,mapping=occ.fragment(groups['GROUT'],groups['FOOTING'])
        # Both inputs contain one solid after subtracting the cylindrical voids.
        groups['GROUT']=[t for t in mapping[0] if t[0]==3]
        groups['FOOTING']=[t for t in mapping[1] if t[0]==3]
        # Imprint coincident interfaces before meshing. Contact nodes are split
        # by body on export; this prevents overlapping CAD facets while retaining
        # independent displacements on each side of every contact interface.
        fragment(list(groups))
        if symmetry_y:
            # DG1 D.4.1 explicitly permits web-plane symmetry for uniaxial N/M/V.
            entities=sorted(set(t for items in groups.values() for t in items))
            span=10*max(c.L,c.B,c.block_h,c.column_height,abs(c.block_xmin),abs(c.block_xmax),
                        abs(c.block_ymin),abs(c.block_ymax),abs(c.footing_bottom_z))
            clip=(3,occ.addBox(-span,-span,-span,2*span,span,2*span))
            _,mapping=occ.cut(entities,[clip])
            mapped=dict(zip(entities,mapping))
            groups={name:list(dict.fromkeys(t for old in items for t in mapped[old] if t[0]==3))
                    for name,items in groups.items()}
            groups={name:items for name,items in groups.items() if items}
        section_boxes = []
        for margin in sorted(set(margins), reverse=True):
            # Partition all materials at the very same submodel boundary.
            # The fragment is only a tool. Discard its volume outside the solids.
            _, axis, cut, low, high = window
            box_low=np.empty(3); box_high=np.empty(3)
            box_low[axis],box_high[axis]=cut-margin,cut+margin
            box_low[1-axis],box_high[1-axis]=low-margin,high+margin
            box_low[2],box_high[2]=-margin,c.tp+margin
            section_boxes.append(dict(window=section_window, margin_mm=margin,
                                      bounds_mm=[box_low.tolist(), box_high.tolist()]))
            entities=list(dict.fromkeys(v for items in groups.values() for v in items))
            tool=occ.addBox(*box_low,*(box_high-box_low))
            _, mapping=occ.fragment(entities,[(3,tool)])
            children=dict(zip(entities,mapping[:-1],strict=True))
            groups={name:list(dict.fromkeys(v for old in items for v in children[old] if v[0]==3))
                    for name,items in groups.items()}
            keep={v for items in groups.values() for v in items}
            extra=[v for v in mapping[-1] if v[0]==3 and v not in keep]
            if extra:
                occ.remove(extra,recursive=True)
        if solid_fillets:
            volumes = [v for values in groups.values() for v in values]
            if len(volumes) != len(set(volumes)):
                raise ValueError("Intersecting component volumes in the solid fillet assembly")
        occ.synchronize()

        def surfaces(name):
            return set(abs(t) for dim,t in gmsh.model.getBoundary(groups[name],False,False) if dim==2)

        def plane_surfaces(name,axis,value):
            result=[]
            for tag in surfaces(name):
                bounds=gmsh.model.getBoundingBox(2,tag)
                if abs(bounds[axis]-value)<1e-5 and abs(bounds[axis+3]-value)<1e-5:
                    result.append(tag)
            return result

        def cylindrical_surfaces(name,x,y,r,z0,z1):
            result=[]
            for tag in surfaces(name):
                bounds=gmsh.model.getBoundingBox(2,tag)
                if bounds[2]<z0-1e-5 or bounds[5]>z1+1e-5 or bounds[5]-bounds[2]<1e-5:continue
                if gmsh.model.getType(2,tag)!='Cylinder':continue
                lo,hi=gmsh.model.getParametrizationBounds(2,tag)
                q=gmsh.model.getValue(2,tag,(np.asarray(lo)+np.asarray(hi))/2)
                if abs(math.hypot(q[0]-x,q[1]-y)-r)<1e-5:result.append(tag)
            return result

        surf={
            'PLATE_BOTTOM':plane_surfaces('PLATE',2,0),
            'GROUT_TOP':plane_surfaces('GROUT',2,0),
            'COLUMN_TOP':sum([plane_surfaces(n,2,c.tp+c.column_height)
                              for n in ('FLANGE1','FLANGE2','WEB')],[]),
        }
        pairs=[]
        # Matched CAD faces have distinct displacement nodes on the rib seat.
        # Fillet roots and the coplanar lateral butt remain connected.
        face_owner = {}
        seats = {}
        for rib in stiffeners if solid_fillets else ():
            if rib.id not in groups:
                continue
            flange = 'FLANGE1' if rib.x < 0 else 'FLANGE2'
            receivers = ['PLATE', flange] if rib.family == 'web' else ['PLATE']
            preserve = set()
            if rib.family == 'flange':
                preserve.update(surfaces(rib.id) & surfaces(flange))
            for side in (-1, 1):
                name = weld_name(rib, side)
                if name in groups:
                    preserve.update(surfaces(rib.id) & surfaces(name))
            released = set()
            for receiver in receivers:
                joint = sorted(surfaces(rib.id) & surfaces(receiver))
                slave, master = rib.id+'_'+receiver, receiver+'_'+rib.id
                surf[slave] = surf[master] = joint
                face_owner[slave] = rib.id
                released.update(joint)
                pairs.append((slave, master, None))
            seats[rib.id] = released, preserve
        if current:
            # Intersect CAD face identities: no grout below the nut footprint.
            common=set(surf['PLATE_BOTTOM'])&set(surf['GROUT_TOP'])
            surf['PLATE_BOTTOM']=sorted(common);surf['GROUT_TOP']=sorted(common)
            pairs.append(('PLATE_BOTTOM','GROUT_TOP',None))
        fixed=set(plane_surfaces('FOOTING',2,c.footing_bottom_z))
        for ax,val in ((0,c.block_xmin),(0,c.block_xmax),(1,c.block_ymin),(1,c.block_ymax)):
            fixed.update(plane_surfaces('FOOTING',ax,val))
        surf['FIXED']=sorted(fixed)
        for i,(x,y) in enumerate(c.anchor_coordinates,1):
            name=f'A{i}'
            if name not in groups:continue
            surf[name+'_BOTTOM']=plane_surfaces(name,2,c.anchor_bottom_z)
            surf[name+'_CONCRETE']=[]
            for tag in plane_surfaces('FOOTING',2,c.anchor_bottom_z):
                cx,cy,cz=occ.getCenterOfMass(2,tag)
                if math.hypot(cx-x,cy-y)<rod_r/10:surf[name+'_CONCRETE'].append(tag)
            if not assembly.washer_welded:
                surf[name+'_WASHER_BOTTOM']=plane_surfaces(name+'_WASHER',2,c.tp)
            if current:
                lower=set(plane_surfaces(name+'_LOWER_NUT',2,0))&set(plane_surfaces('PLATE',2,0))
                surf[name+'_LOWER_TOP']=sorted(lower)
                surf['PLATE_'+name+'_LOWER']=sorted(lower)
                pairs.append(('PLATE_'+name+'_LOWER',name+'_LOWER_TOP',None))
                surf[name+'_GROUT_SHAFT']=cylindrical_surfaces(name,x,y,rod_r,-c.grout_t,-assembly.lower_nut_height)
                surf['GROUT_'+name+'_SHAFT']=cylindrical_surfaces('GROUT',x,y,rod_r,-c.grout_t,-assembly.lower_nut_height)
                if surf[name+'_GROUT_SHAFT']:
                    pairs.append((name+'_GROUT_SHAFT','GROUT_'+name+'_SHAFT',None))
                else:
                    del surf[name+'_GROUT_SHAFT'];del surf['GROUT_'+name+'_SHAFT']
                surf[name+'_EMBEDDED_SHAFT']=cylindrical_surfaces(name,x,y,rod_r,c.anchor_bottom_z,-c.grout_t)
                surf['FOOTING_'+name+'_SHAFT']=cylindrical_surfaces('FOOTING',x,y,rod_r,c.anchor_bottom_z,-c.grout_t)
                # Exact tip equations intersect this contact boundary;
                # the current deck uses face-to-face penalty, not mortar.
                pairs.append(('FOOTING_'+name+'_SHAFT',name+'_EMBEDDED_SHAFT',None))
                surrounding=surfaces(name+'_LOWER_NUT')&surfaces('GROUT')
                surf[name+'_LOWER_GROUT']=sorted(surrounding)
                surf['GROUT_'+name+'_LOWER']=sorted(surrounding)
                pairs.append((name+'_LOWER_GROUT','GROUT_'+name+'_LOWER',None))
                surf['PLATE_'+name+'_HOLE']=cylindrical_surfaces('PLATE',x,y,elastic_hole/2,0,c.tp)
                if assembly.shear_path=='anchor_bearing':
                    surf[name+'_PLATE_SHAFT']=cylindrical_surfaces(name,x,y,rod_r,0,c.tp)
                    # Coincident geometry with independent displacement nodes.
                    # No CLEARANCE offset, welded washer or rod/plate tie.
                    pairs.append((name+'_PLATE_SHAFT','PLATE_'+name+'_HOLE',None))
        if not assembly.washer_welded:
            surf['PLATE_TOP']=plane_surfaces('PLATE',2,c.tp)
            if current:
                for i in range(1,c.count+1):
                    name=f'A{i}'
                    if name in groups:
                        common=set(surf[name+'_WASHER_BOTTOM'])&set(surf['PLATE_TOP'])
                        surf[name+'_WASHER_BOTTOM']=sorted(common)
                        surf['PLATE_'+name+'_UPPER']=sorted(common)
                        pairs.append((name+'_WASHER_BOTTOM','PLATE_'+name+'_UPPER',None))
        if current and assembly.shear_path=='shear_lug':
            for support in ('GROUT','FOOTING'):
                common=surfaces('LUG')&surfaces(support)
                surf['LUG_'+support]=sorted(common);surf[support+'_LUG']=sorted(common)
                pairs.append(('LUG_'+support,support+'_LUG',None))
        def body(name):
            if name in ('GROUT','FOOTING'):return 'CEMENT'
            if name.startswith('A') and not assembly.washer_welded:return name.split('_')[0]
            return 'STEEL'
        if symmetry_y:
            for name in groups:
                values=plane_surfaces(name,1,0)
                if values:
                    label = 'SYMMETRY_'+(name if name in seats else body(name))
                    surf.setdefault(label,[]).extend(values)
                    if name in seats:
                        face_owner[label] = name
            surf={name:sorted(set(values)) for name,values in surf.items()}
        if any(not tags for tags in surf.values()):
            raise RuntimeError('Interface vazia: '+', '.join(n for n,v in surf.items() if not v))

        # DG1 D.5 guidance: 10 across plate and section, two through plate,
        # and four across rod. Refined locally; no thin-component coarse mesh.
        group_size={n:c.mesh_size for n in groups}
        group_size['PLATE']=min(c.mesh_size,c.L/10,c.B/10,c.tp/2)
        group_size['GROUT']=min(c.mesh_size,c.grout_t/2)
        group_size['FOOTING']=max(c.mesh_size,min(c.block_h,c.L,c.B)/5)
        for name in ('FLANGE1','FLANGE2'):group_size[name]=min(c.mesh_size,p.bf/10)
        group_size['WEB']=min(c.mesh_size,p.d/10)
        for rib in ribs(c):group_size[rib.id]=min(c.mesh_size,rib.thickness,rib.height/4)
        for i in range(1,c.count+1):
            group_size[f'A{i}']=min(c.mesh_size,c.rod_pitch_diameter/4)
            for suffix in ('_WASHER','_NUT'):
                group_size[f'A{i}'+suffix]=min(c.mesh_size,c.anchor_washer_t/2,c.rod_pitch_diameter/4)
            if current:group_size[f'A{i}_LOWER_NUT']=min(c.mesh_size,assembly.lower_nut_height/2,c.rod_pitch_diameter/4)
        if 'LUG' in groups:group_size['LUG']=min(c.mesh_size,c.lug_t/2,c.lug_bh/10)
        # Values > 1 are deliberately coarse diagnostics, not DG1 D.5 meshes.
        # Values < 1 allow an explicit refinement study of the same geometry.
        group_size={name:size*mesh_factor for name,size in group_size.items()}
        # Restricted background fields permit a coarse far-field footing without
        # making the complete block as fine as the small anchor-hole vertices.
        field_ids=[]
        for name,entities in groups.items():
            ff=gmsh.model.mesh.field.add('MathEval')
            h = group_size[name]
            expr = str(h)
            if far_scale > 1 and name in ('FLANGE1','FLANGE2','WEB','FOOTING'):
                # Preserve the original targets up to one section depth above
                # the joint or to the elevation of the embedded anchor tips.
                distance = (f'z-({c.tp+p.d})' if name != 'FOOTING' else
                            f'({c.anchor_bottom_z})-z')
                expr = f'Min({h*far_scale}, {h}+0.25*Max(0,{distance}))'
            gmsh.model.mesh.field.setString(ff,'F',expr)
            rr=gmsh.model.mesh.field.add('Restrict')
            gmsh.model.mesh.field.setNumber(rr,'InField',ff)
            gmsh.model.mesh.field.setNumbers(rr,'VolumesList',[t for d,t in entities])
            gmsh.model.mesh.field.setNumbers(rr,'SurfacesList',list(surfaces(name)))
            field_ids.append(rr)
        if solid_fillets:
            # The weld and the adjoining root/toe have the same local size target.
            for name, entities in groups.items():
                if not name.startswith('W_'):
                    continue
                boundary = sorted(surfaces(name))
                dist = gmsh.model.mesh.field.add('Distance')
                gmsh.model.mesh.field.setNumbers(dist, 'FacesList', boundary)
                gmsh.model.mesh.field.setNumber(dist, 'Sampling', 30)
                size = gmsh.model.mesh.field.add('MathEval')
                gmsh.model.mesh.field.setString(size, 'F', f'{fillet_size}+0.30*F{dist}')
                field_ids.append(size)
        if joint_size is not None:
            # Through-thickness influence regions at the flange and rib roots.
            # A bounded region and a continuous ramp avoid refining entire bodies.
            boxes = [(abs(p.d/2), c.B/2, p.tf/2, c.B/2)]
            for rib in stiffeners:
                x0,x1,y0,y1=rib.plan_box
                boxes.append((abs((x0+x1)/2), abs((y0+y1)/2), (x1-x0)/2, (y1-y0)/2))
            for x,y,hx,hy in sorted(set(boxes)):
                ff=gmsh.model.mesh.field.add('MathEval')
                dx=f'Max(0,Abs(Abs(x)-{x})-{hx})'
                dy=f'Max(0,Abs(Abs(y)-{y})-{hy})'
                dz=f'Max(0,Max(-z,z-{c.tp+c.tp/2}))'
                expr=f'{joint_size}+0.28*Sqrt(({dx})^2+({dy})^2+({dz})^2)'
                gmsh.model.mesh.field.setString(ff,'F',expr)
                field_ids.append(ff)
        if root_size is not None:
            # Resolve the first millimetre under both longitudinal toes of the rib
            # body, where the fixed physical cuts meet the plate. Intersecting
            # flange edges and the shank at the lower plate face have separate cuts.
            def add_band(dx, dy, dz):
                tag = gmsh.model.mesh.field.add('MathEval')
                expr = f'{root_size}+0.45*Sqrt(({dx})^2+({dy})^2+({dz})^2)'
                gmsh.model.mesh.field.setString(tag, 'F', expr)
                field_ids.append(tag)

            def outside(axis, low, high):
                return f'Max(0,Max({low}-({axis}),({axis})-({high})))'

            depth = outside('z', c.tp-1, c.tp)
            for rib in stiffeners:
                x0,x1,y0,y1 = rib.plan_box
                if rib.family == 'web':
                    for y in (y0,y1):
                        add_band(outside('x',x0,x1), f'y-({y})', depth)
                else:
                    for x in (x0,x1,rib.x + p.tf/2,rib.x - p.tf/2):
                        add_band(f'x-({x})', outside('y',y0,y1), depth)
                    add_band(outside('x',x0,x1), f'y-({rib.y})', depth)
            for x,y in c.anchor_coordinates:
                radial = f'Sqrt((x-({x}))^2+(y-({y}))^2)'
                add_band(f'Max(0,{radial}-{c.rod_pitch_diameter/2})','0',outside('z',-.5,.5))
        if vertical_tip_size is not None:
            leg = c.base.rib_fillet_leg
            # Both web rib tips and both sides of their welds, including the
            # terminal 1 mm of physical throat. Symmetric models retain y >= 0.
            extent = leg / 2
            tip_z = c.tp + c.stiffener_height - 0.5
            tip_x = p.d / 2 + extent
            tip_y = c.stiffener_t / 2 + extent
            dx = f"Max(0,Abs(Abs(x)-({tip_x}))-({extent}))"
            dy = f"Max(0,Abs(Abs(y)-({tip_y}))-({extent}))"
            dz = f"Max(0,Abs(z-({tip_z}))-0.5)"
            tag = gmsh.model.mesh.field.add("MathEval")
            gmsh.model.mesh.field.setString(tag, "F", f"{vertical_tip_size}+0.45*Sqrt(({dx})^2+({dy})^2+({dz})^2)")
            field_ids.append(tag)
        if section_size is not None:
            _, axis, cut, low, high = window
            normal, transverse = ("x","y") if axis == 0 else ("y","x")
            along = f"Max(0,Max(({low})-{transverse},{transverse}-({high})))"
            depth = f"Max(0,Max(-z,z-({c.tp})))"
            distance = f"Sqrt(({normal}-({cut}))^2+({along})^2+({depth})^2)"
            tag = gmsh.model.mesh.field.add('MathEval')
            gmsh.model.mesh.field.setString(tag,'F',f"{section_size}+0.45*{distance}")
            field_ids.append(tag)
            if section_top_size is not None:
                top_distance = f"Sqrt(({normal}-({cut}))^2+({along})^2+(z-({c.tp}))^2)"
                tag = gmsh.model.mesh.field.add("MathEval")
                gmsh.model.mesh.field.setString(tag, "F", f"{section_top_size}+0.45*{top_distance}")
                field_ids.append(tag)
        field=gmsh.model.mesh.field.add('Min')
        gmsh.model.mesh.field.setNumbers(field,'FieldsList',field_ids)
        gmsh.model.mesh.field.setAsBackgroundMesh(field)
        gmsh.option.setNumber('Mesh.MeshSizeFromPoints',0)
        gmsh.option.setNumber('Mesh.MeshSizeFromCurvature',12 if current else 0)
        gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary',0)
        gmsh.option.setNumber('Mesh.MeshSizeMax',max(group_size.values())*far_scale)
        if current:
            # Resolve concentric contact boundaries even in coarse diagnostics;
            # a coarse polygon must not intersect a neighbouring cylindrical face.
            gmsh.option.setNumber('Mesh.MinimumCirclePoints',24)
        gmsh.option.setNumber('Mesh.Algorithm3D',1)
        gmsh.model.mesh.generate(3)
        gmsh.model.mesh.setOrder(2)
        # Run native high-order optimization serially for reproducible diagnostics.
        gmsh.option.setNumber('General.NumThreads',1)
        gmsh.model.mesh.optimize('HighOrder')
        _,all_tags,_=gmsh.model.mesh.getElements(3)
        determinants=gmsh.model.mesh.getElementQualities(np.concatenate(all_tags),'minDetJac')
        if len(determinants)==0 or not np.isfinite(determinants).all() or min(determinants)<=0:
            raise RuntimeError('Malha com jacobiano não positivo; não enviar ao cálculo.')
        for name,entities in groups.items():
            tag=gmsh.model.addPhysicalGroup(3,[t for d,t in entities])
            gmsh.model.setPhysicalName(3,tag,name)
        for name,tags in surf.items():
            tag=gmsh.model.addPhysicalGroup(2,tags)
            gmsh.model.setPhysicalName(2,tag,name)
        gmsh.write(str(directory/'model.msh'))

        node_tags,coords,_=gmsh.model.mesh.getNodes()
        raw_nodes={int(n):xyz.tolist() for n,xyz in zip(node_tags,np.asarray(coords).reshape(-1,3))}
        def surface_nodes(tags):
            return {int(n) for tag in tags
                    for n in gmsh.model.mesh.getNodes(2,tag,includeBoundary=True)[0]}
        released_nodes = {name:surface_nodes(release)-surface_nodes(keep)
                          for name,(release,keep) in seats.items()}
        if any(not ids for ids in released_nodes.values()):
            raise ValueError("Rib seat did not release any nodes")
        nodes={};node_map={}
        def split_node(n,part):
            if part in released_nodes and int(n) not in released_nodes[part]:
                part = 'STEEL'
            key=(int(n),part)
            if key not in node_map:
                tag=len(node_map)+1;node_map[key]=tag;nodes[tag]=raw_nodes[int(n)]
            return node_map[key]
        elems={};sets={}
        for name,entities in groups.items():
            ids=[]
            for dim,tag in entities:
                typ,tags,conn=gmsh.model.mesh.getElements(3,tag)
                for et,ee,nn in zip(typ,tags,conn):
                    if et!=11:raise RuntimeError('A malha deve conter somente tetraedros quadráticos.')
                    for eid,en in zip(ee,np.asarray(nn).reshape(-1,10)):
                        # Gmsh edges 8,9 are (3,2),(1,3); CalculiX expects the reverse.
                        elems[int(eid)]=[split_node(en[j],name if name in seats else body(name)) for j in (0,1,2,3,4,5,6,7,9,8)]
                        ids.append(int(eid))
            sets[name]=sorted(set(ids))
        steel_ids=set().union(*(set(v) for n,v in sets.items() if n not in ('FOOTING','GROUT')))
        cement_ids=set(sets['FOOTING'])|set(sets['GROUT'])
        if steel_ids&cement_ids or set(sets['FOOTING'])&set(sets['GROUT']):
            raise RuntimeError('Volume atribuído a materiais diferentes; não enviar ao cálculo.')
        faces={}
        for name,tags in surf.items():
            if name in face_owner:part=face_owner[name]
            elif name.startswith('SYMMETRY_'):part=name.removeprefix('SYMMETRY_')
            elif name.startswith(('GROUT_','FOOTING_')) or name=='FIXED' or name.endswith('_CONCRETE'):part='CEMENT'
            elif name.startswith('A') and not assembly.washer_welded:part=name.split('_')[0]
            else:part='STEEL'
            ff=[]
            for tag in tags:
                types,_,conn=gmsh.model.mesh.getElements(2,tag)
                for et,nn in zip(types,conn):
                    if et!=9:raise RuntimeError('A interface deve conter triângulos quadráticos.')
                    ff.extend([[split_node(n,part) for n in face] for face in np.asarray(nn).reshape(-1,6)])
            faces[name]=ff
        for slave, master, _ in pairs:
            if slave in face_owner:
                if len(faces[slave]) != len(faces[master]) or any(
                    set(a)==set(b) for a,b in zip(faces[slave],faces[master])
                ):
                    raise ValueError('Bonded or unmatched contact facet on '+slave)
        if {n for f in faces['PLATE_BOTTOM'] for n in f}&{n for f in faces['GROUT_TOP'] for n in f}:
            raise RuntimeError('Contato placa–graute indevidamente colado por nós compartilhados.')
        model={'nodes':nodes,'elements':elems,'sets':sets,'faces':faces,
               'input':c.to_dict(),'assembly':asdict(assembly),
               'units':{'force':'N','length':'mm','stress':'MPa'},
               'element':'C3D10','qualified_for_design':False,
               'symmetry_y':symmetry_y,
               'minimum_jacobian':float(min(determinants)),
               'mesh_factor':float(mesh_factor),
               'coarse_diagnostic_mesh':mesh_factor>1.,
               'gmsh_file_is_geometry_preview_only':True,
               'group_mesh_sizes':group_size}
        if solid_fillets:
            model['solid_rib_fillets'] = dict(leg_mm=leg, target_mm=fillet_size,
                root_growth=0.30, released_nodes={name:len(ids) for name,ids in released_nodes.items()},
                upper_washer_gap_mm=min(washer_gap(c, r, leg) for r in stiffeners))
        if align_plate_sections:
            model['aligned_plate_sections'] = dict(x_mm=xcuts, y_mm=ycuts)
            if section_size is not None:
                model['window_mesh_control'] = dict(index=section_window, window=window, target_mm=section_size, growth=0.45)
                if section_top_size is not None:
                    model["window_mesh_control"]["top_edge_target_mm"] = section_top_size
            if section_boxes:
                model["section_box"] = section_boxes[0]
                if len(section_boxes) > 1:
                    model["inner_section_boxes"] = section_boxes[1:]
        if vertical_tip_size is not None:
            model["vertical_fillet_tip_control"] = dict(target_mm=vertical_tip_size, end_length_mm=1.,
                growth=0.45, x_center_abs_mm=tip_x, y_center_abs_mm=tip_y, z_center_mm=tip_z, plan_half_width_mm=extent)
        from lro.base_stiffeners import lateral_joint
        if lateral_joint(c) is not None:
            model['lateral_rib_joint'] = lateral_joint(c)
        if root_size is not None:
            model['section_refinement'] = dict(target_mm=root_size, plate_depth_mm=1.,
                shank_half_depth_mm=.5, growth=.45)
        if joint_size is not None:
            model['local_mesh_control'] = dict(target_mm=joint_size, far_scale=far_scale,
                growth_slope=.28, through_plate=True, reference_mesh_factor=mesh_factor,
                far_growth_slope=.25, upper_limit_z_mm=c.tp+p.d, deep_limit_z_mm=c.anchor_bottom_z)
        if current:
            model['formulation']='frictionless_leveling_nut_contact_v1'
            model['contact_pairs']=[{'slave':s,'master':m,'initial_clearance':gap} for s,m,gap in pairs]
            model['preparation']=preparation
            model['elastic_hole_geometry']=preparation['elastic_hole_geometry']
            model['idealizations']=['Elastic circular equivalent nuts with explicit bearing dimensions',
                                   'No preload; no bonded shank; frictionless normal contact',
                                   'Anchor tips tied to actual concrete at supplied embedment depth']
            model['contact_validation_pending']=True
            model['radial_offset_known_limitation']=False
            if assembly.shear_path=='anchor_bearing':
                model['idealizations'].append('User-authorized fitted elastic plate hole; physical hole retained for drawings and resistance checks')
        (directory/'mesh.json').write_text(json.dumps(model,separators=(',',':')))
        return model
    except Exception:
        (directory/'mesh_failure.log').write_text('\n'.join(gmsh.logger.get()))
        gmsh.write(str(directory/'mesh_failure.brep'))
        raise
    finally:
        gmsh.logger.stop()
        gmsh.finalize()
