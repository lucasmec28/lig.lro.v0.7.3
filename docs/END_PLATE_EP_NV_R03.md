# End plate EP-NV-R03 — barra inclinada

27/11/2026. Extensão do modelo nominal EP-NV-R01/R02 para inclinação no plano
da alma, com chapa vertical na mesa da coluna. O responsável confirmou V
perpendicular à barra, N na seção completa e V na alma/soldas da alma.
A classificação como rótula e a análise global continuam externas ao modelo.

## Entradas e convenção

- α em graus: olhando da coluna para a barra, positivo sobe, negativo desce.
- N paralelo ao eixo da barra: tração positiva, compressão negativa.
- V perpendicular ao eixo, no plano da alma. V+ gira o eixo N+ em 90° no
  sentido horário no croqui; V negativo inverte a seta.
- N e V são ações estáticas já combinadas e majoradas, no mesmo caso.
  Não fornecer esforços previamente decompostos. M externo é nulo.
- Conferir o extremo analisado e os sentidos locais do Robot; sinais de
  reações ou de eixos locais diferentes não são automaticamente equivalentes.

A nota e o croqui ficam junto aos campos de esforços. Abaixo deles aparecem
as componentes da entrada na chapa, em kgf. A tabela Word identifica também
o caso usado para dimensionar, inclusive o fator de conferência mínima quando
ativado. Essa conferência continua proporcional e preserva os sinais locais.

## Geometria e transformação

Para x afastando-se da coluna e y vertical para baixo:

```text
eN = (cosα, −senα)          eV = (senα, cosα)
Nch = N cosα + V senα      Vch = V cosα − N senα
dc = d/cosα               tfc = tf/cosα
hc = h/cosα               hp = dc + 2·sobra
```

O corte é vertical na face da chapa. Largura do perfil e espessura da alma
não mudam. Passo e sobras são verticais; o grupo é centrado no corte.
O desenho frontal usa o contorno projetado; o lateral mostra a inclinação,
as dimensões e as setas locais. O modelo exige |α|<90°; não há aproximação
para uma barra paralela à chapa. Não inclui excentricidade adicional.

## Caminhos de força

As áreas e esforços locais da viga não são aumentados pela projeção.
N é repartido pela área real das duas mesas e da alma com concordâncias;
V permanece integralmente na alma. Essas parcelas são giradas separadamente.

Nas bandas tributárias verticais, somam-se parcelas normais positivas para
solicitar os parafusos e negativas para contato. Conservadoramente, não se
cancela tração da mesa com compressão da alma ou vice-versa, mesmo dentro
da mesma banda. A soma algébrica mantém Nch e o momento centrado nulo.
A pressão de contato é a maior pressão comprimida de alma ou mesa no corte,
sem diluir por áreas tracionadas. Faces de contato seguem a especificação
de fabricação já adotada na R01, NBR 6.6.2.

Parafusos e contato nos furos recebem a resultante Vch uniformemente.
Cortes e flexão da chapa usam conservadoramente |Vch,alma|+2|Vch,mesa|:
cancelamento da resultante não elimina forças internas da chapa. O escoamento
local da alma da coluna usa a soma dos módulos das parcelas normais; seu
enrugamento recebe as parcelas comprimidas. Não se adiciona crédito por
contenção das faixas da chapa pelas mesas.

## Soldas

A NBR fornecida, 6.2.2.2(b), define a garganta pela distância da raiz à face
teórica e a perna ao longo das faces de fusão. Para pernas iguais, a garganta
geométrica oblíqua é w·cos(ψ/2), com ψ=90°±α. A alma mantém diedro de 90°,
com comprimento vertical projetado. Não há ganho direcional de resistência.

O complemento para juntas oblíquas é AWS D1.1/D1.1M:2020, 4.4.3 e Tabela 4.2,
conforme remissão geral da NBR 6.2.1.1. Quando o lado agudo é menor que 60°,
processo e posição real de soldagem determinam a perda Z. Os campos só aparecem
para |α|>30°, sem seleção técnica automática. GMAW-S não está coberto pela opção
MIG/MAG. Sem dados/cobertura, a parcela fica sem crédito e a conclusão das
soldas das mesas fica pendente; sua resistência subtotal não é uma aprovação
nem uma falha resistente demonstrada da solda completa. Ângulo agudo <30°
exige detalhe específico; não recebe crédito por esta rotina.

As duas mesas são verificadas com suas áreas de garganta individuais e governa
a menor resistência. O desconto conservador de 2w nas extremidades e o limite
de filete contínuo curto wcalc=min(w,Lútil/4) da implementação anterior foram
mantidos. A fabricação deve especificar as gargantas efetivas, a preparação
da borda obtusa e o procedimento de soldagem. Sem crédito a penetração adicional,
convexidade ou abertura de raiz.

Fontes consultadas:

- NBR 8800:2024 corrigida 2025 fornecida: pp. 73, 75, 80–81 impressas.
- [Índice oficial AWS 2020](https://pubs.aws.org/Download_PDFS/D1_1_D1_1M_2020_index_PV.pdf).
- [Texto AWS 2020, 4.4.3 e Tabela 4.2](https://studylib.net/doc/27436663/aws-d1.1-2020).
- Conferência cruzada da tabela com AWS 2015, 2.4.3/Tabela 2.2, pp. 7–8 e 16.

## Resultados, limites e compatibilidade

As duas versões Word mantêm duas tabelas: entradas/propriedades e resultados.
A completa acrescenta desenho, transformação, gargantas por trecho, fontes
e desenvolvimento. Avisos e pendências permanecem visíveis e exportáveis.
Falhas reais de resistência/detalhamento continuam sinalizadas.

A montagem é conferida na projeção sobre a chapa, com o envelope de ferramenta
informado. Protrusão dos parafusos, comprimento de soquete e acesso 3D exigem
conferência no detalhamento. Não se afirma aprovação da montagem tridimensional.

Projetos sem ângulo abrem com 0°. A serialização a 0° conserva a identidade
anterior; projetos inclinados guardam `inclination`, `weld_process` e
`weld_position`. As rotas de momento conservam seus resultados e não aceitam
um ângulo não nulo. Alterar o ângulo invalida o Word gerado anteriormente.

## Verificação

Testes cobrem sinais independentes de N/V, ±30°, ±45°, ±60°, transformação
inversa, conservação da resultante, equilíbrio por bandas, cancelamentos,
pressão de contato, gargantas e Z, dados ausentes, importação, persistência,
desenho e Word. Comparação com a R02 preservou os sete presets; os cinco
de momento conservaram integralmente verificações e geometria.

```sh
python build_w_gusset_overlay.py
python -m pytest -q tests/test_end_plate_prying.py tests/test_end_plate_nv.py tests/test_end_plate_split_weld.py tests/test_end_plate_inclined.py
python -m pytest -q tests/test_end_plate_ui.py test_catalogue_home.py
```

Implantação: publicar app.py, dg39_candidate.zip e requirements.txt juntos.
O arquivo base codigo_lro.zip permanece intacto.
