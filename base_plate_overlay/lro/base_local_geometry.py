"""Physical geometry for the local base model (N, mm, MPa).

No analytical Type 1 reactions are evaluated for internal or mixed anchors.
Coordinates: x along the column depth, y along the flanges, z upwards.
The underside of the base plate is z=0. N>0 is compression; V>0 is +x;
M>0 compresses the +x side. All input actions refer to z=tp.
Source for the local domain: AISC DG1, 3rd ed., Appendix D.4.
"""
from dataclasses import dataclass, fields
import math
from .base_plate import BasePlate, detail_reference
from .models import Profile
from .base_stiffeners import ribs


@dataclass(frozen=True)
class LocalBase:
    """Explicit model data; no default foundation stiffness or anchor length."""
    base: BasePlate
    plate_length: float
    plate_width: float
    anchor_layout: str
    external_per_row: int
    external_offset: float
    external_pitch: float
    internal_rows: int
    internal_pitch: float
    internal_gauge: float
    rod_pitch_diameter: float
    steel_E: float
    steel_nu: float
    concrete_E: float
    concrete_nu: float
    grout_E: float
    grout_nu: float
    mesh_size: float
    convergence_percent: float

    @property
    def L(self): return self.plate_length

    @property
    def B(self): return self.plate_width

    @property
    def column(self): return self.base.column

    def __getattr__(self, name):
        # Only physical input fields may be shared. In particular, never expose
        # Type 1 derived dimensions, moment transport or resistance properties.
        if name not in {f.name for f in fields(BasePlate)}:
            raise AttributeError(name)
        return getattr(object.__getattribute__(self,'base'),name)

    @property
    def anchor_coordinates(self):
        result=[]
        if self.anchor_layout in ('external','mixed'):
            for x in (-self.external_offset,self.external_offset):
                for j in range(self.external_per_row):
                    result.append((x,(j-(self.external_per_row-1)/2)*self.external_pitch))
        if self.anchor_layout in ('internal','mixed'):
            for i in range(self.internal_rows):
                x=(i-(self.internal_rows-1)/2)*self.internal_pitch
                for y in (-self.internal_gauge/2,self.internal_gauge/2):result.append((x,y))
        return tuple(result)

    @property
    def count(self): return len(self.anchor_coordinates)

    @property
    def column_height(self):
        # DG1 D.4.1(1): at least 5d above the plate.
        return 5*self.column.d

    @property
    def anchor_bottom_z(self): return -self.grout_t-self.hef

    @property
    def footing_bottom_z(self): return -self.grout_t-self.block_h

    @property
    def washer_top_z(self): return self.tp+self.anchor_washer_t

    @property
    def rod_length(self): return self.washer_top_z-self.anchor_bottom_z

    @property
    def top_actions(self):
        # Transport the moment, retaining V and N. No extra V*H at the base.
        return {'Fz':-self.N,'Fx':self.V,'My':self.M-self.V*self.column_height}

    @property
    def plate_hole(self): return detail_reference(self.base)['df']

    def prepare_contact(self, shear_path, *, lower_washer=False):
        """Current assembly specification; no implicit legacy-model conversion."""
        from .base_local_contact import prepare_contact
        return prepare_contact(self, shear_path, lower_washer=lower_washer)

    def to_dict(self):
        return {'connection_type':'base_fixed_local_cfe','schema':1,
                'base':self.base.to_dict(),
                'local':{f.name:getattr(self,f.name) for f in fields(self) if f.name!='base'}}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)!={'connection_type','schema','base','local'}:
            raise ValueError('JSON local incompleto ou com campos desconhecidos.')
        if data['connection_type']!='base_fixed_local_cfe' or type(data['schema']) is not int or data['schema']!=1:
            raise ValueError('Tipo/versão do modelo local não reconhecido.')
        keys={f.name for f in fields(cls) if f.name!='base'}
        if not isinstance(data['local'],dict) or set(data['local'])!=keys:
            raise ValueError('Entradas locais incompletas ou desconhecidas; não serão preenchidas por inferência.')
        obj=cls(BasePlate.from_dict(data['base']),**data['local'])
        errors=obj.validate()
        if errors:raise ValueError('; '.join(errors))
        return obj

    def validate(self):
        errors=[]
        if not isinstance(self.base,BasePlate):return ['Dados da base ausentes.']
        if not isinstance(self.column,Profile):return ['Seção do pilar inválida.']
        if self.anchor_layout not in ('external','internal','mixed'):
            errors.append('Selecione chumbadores externos, internos ou ambos.')
        numeric=[f.name for f in fields(self) if f.name not in ('base','anchor_layout','external_per_row','internal_rows')]
        for name in numeric:
            v=getattr(self,name)
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):
                errors.append(name+': número real finito obrigatório.')
        for name in ('external_per_row','internal_rows'):
            if type(getattr(self,name)) is not int:errors.append(name+': quantidade inteira obrigatória.')
        for name in ('tp','db','grout_t','hef','block_h','block_xmin','block_xmax',
                     'block_ymin','block_ymax','anchor_washer_t','anchor_washer_side','N','M','V'):
            value=getattr(self.base,name)
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                errors.append(name+': número real finito obrigatório.')
        for name in ('d','bf','tw','tf'):
            value=getattr(self.column,name)
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:
                errors.append('Pilar: '+name+' deve ser positivo e finito.')
        if errors:return errors
        for name in ('tp','db','grout_t','hef','block_h','anchor_washer_t','anchor_washer_side'):
            if getattr(self.base,name)<=0:errors.append(name+': informe valor positivo.')
        for name in ('plate_length','plate_width','rod_pitch_diameter','steel_E','concrete_E','grout_E','mesh_size'):
            if getattr(self,name)<=0:errors.append(name+': informe valor positivo.')
        for name in ('steel_nu','concrete_nu','grout_nu'):
            if not -1<getattr(self,name)<.5:errors.append(name+': coeficiente de Poisson fora do domínio elástico.')
        if not 0<self.convergence_percent<100:
            errors.append('Informe a tolerância de convergência adotada, entre 0 e 100%.')
        if self.anchor_layout in ('external','mixed'):
            if self.external_per_row not in (2,3,4):errors.append('Use 2, 3 ou 4 chumbadores em cada linha externa.')
            if self.external_pitch<=0 or self.external_offset<=0:errors.append('Passo e afastamento externos devem ser positivos.')
        if self.anchor_layout in ('internal','mixed'):
            if self.internal_rows not in (1,2,3,4):errors.append('Use de 1 a 4 posições internas em duas colunas.')
            if self.internal_pitch<=0 or self.internal_gauge<=0:errors.append('Passo e gabarito internos devem ser positivos.')
        if errors:return errors
        p=self.column
        if p.d<=2*p.tf or p.bf<=p.tw:errors.append('Dimensões incompatíveis com a seção I do pilar.')
        if self.stiffener_detail not in ('none','web','flange','both'):
            errors.append('Converta explicitamente o detalhe legado das nervuras antes de preparar o modelo local.')
        from .base_stiffeners import families,FAMILY_FIELDS
        for family in families(self):
            for name in FAMILY_FIELDS[family]:
                value=getattr(self,name)
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
                    errors.append(name+': número real finito obrigatório.')
        if errors:return errors
        if self.L<=p.d or self.B<=p.bf:errors.append('A placa deve conter a seção completa do pilar.')
        if self.rod_pitch_diameter>self.db:errors.append('Diâmetro de passo maior que o diâmetro nominal da haste.')
        if self.hef<=0 or self.hef>=self.block_h:errors.append('A cota de ancoragem deve ficar dentro da altura real do bloco.')
        if self.block_xmin>-self.L/2 or self.block_xmax<self.L/2 or self.block_ymin>-self.B/2 or self.block_ymax<self.B/2:
            errors.append('O bloco informado não contém toda a placa em planta.')
        try:hole=self.plate_hole
        except (ValueError,KeyError,StopIteration,TypeError,AttributeError):
            errors.append('Informe um diâmetro e um furo de placa reconhecidos.');return errors
        if not isinstance(hole,(int,float)) or not math.isfinite(hole) or hole<=self.db:
            errors.append('O furo da placa deve ter diâmetro finito maior que a haste.');return errors
        h=hole/2;half=self.anchor_washer_side/2
        if self.anchor_washer_side<=hole:
            errors.append('A arruela superior deve ultrapassar o furo da placa.')
        footprint=[(-p.d/2,-p.d/2+p.tf,-p.bf/2,p.bf/2),
                   (p.d/2-p.tf,p.d/2,-p.bf/2,p.bf/2),
                   (-p.d/2+p.tf,p.d/2-p.tf,-p.tw/2,p.tw/2)]
        footprint += [r.plan_box for r in ribs(self)]
        xy=self.anchor_coordinates
        for i,(x,y) in enumerate(xy,1):
            if abs(x)+max(h,half)>=self.L/2 or abs(y)+max(h,half)>=self.B/2:
                errors.append(f'A{i}: furo ou arruela ultrapassa a borda da placa.')
            for box in footprint:
                if min(box[1],x+half)>max(box[0],x-half) and min(box[3],y+half)>max(box[2],y-half):
                    errors.append(f'A{i}: arruela intercepta o pilar ou uma nervura.');break
            for j,(xx,yy) in enumerate(xy[:i-1],1):
                if abs(x-xx)<2*half and abs(y-yy)<2*half:errors.append(f'Arruelas A{j}/A{i} se sobrepõem.')
        for rib in ribs(self):
            if not rib.valid_outline:errors.append(f'Nervura {rib.id}: contorno inválido.')
            x0,x1,y0,y1=rib.plan_box
            if x0 < -self.L/2 or x1 > self.L/2 or y0 < -self.B/2 or y1 > self.B/2:
                errors.append(f'Nervura {rib.id}: contorno ultrapassa a placa.')
        return errors


def concrete_E_dg1(fck_MPa):
    """DG1 D.5: 57000*sqrt(fc') with both quantities in psi; explicit option."""
    if isinstance(fck_MPa,bool) or not isinstance(fck_MPa,(int,float)) or not math.isfinite(fck_MPa) or fck_MPa<=0:
        raise ValueError('fc positivo, em MPa, obrigatório.')
    psi_MPa=.006894757293168
    return 57000*math.sqrt(fck_MPa/psi_MPa)*psi_MPa


def convergence(coarse,fine):
    """Report changes, without inventing an acceptance tolerance.

    Both dictionaries must contain the same nonnegative envelopes or signed
    resultants. A 0 -> nonzero change cannot pass a relative-only criterion.
    """
    if not coarse or set(coarse)!=set(fine):raise ValueError('Grandezas ausentes ou diferentes entre malhas.')
    rows=[]
    for key in sorted(coarse):
        a,b=coarse[key],fine[key]
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in (a,b)):
            raise ValueError('Resultado não finito na comparação das malhas.')
        absolute=abs(b-a);relative=100*absolute/max(abs(a),abs(b)) if max(abs(a),abs(b)) else 0.
        rows.append({'quantity':key,'coarse':a,'fine':b,'absolute_change':absolute,'percent_change':relative})
    return rows
