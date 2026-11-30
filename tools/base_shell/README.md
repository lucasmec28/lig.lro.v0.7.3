# Cascas e componentes — protótipo de desenvolvimento

Autorizado pelo usuário em 28/11/2026. **Fora do pacote Streamlit; sem aprovação
resistente.** O objetivo é obter solicitações confiáveis para as verificações
dos componentes.

## Escopo vigente e retomada — 30/11/2026

O usuário definiu V pelos chumbadores por contato haste–furo, sem arruelas
soldadas, ou por barra de cisalhamento, sem crédito ao atrito placa–apoio.
Ver [definição de escopo](../../docs/BASE_CISALHAMENTO_ESCOPO.md).
As opções históricas de aderência/atrito e arruelas soldadas descritas
abaixo não representam essa definição. Este código não foi adaptado nesta
correção; não usar seus casos históricos para aprovar o escopo vigente.
A base foi retomada após confirmação da porca de nivelamento, grout a 45°
envolvendo as hastes e folga de contato zero apenas na análise.
`LocalBase.prepare_contact()` registra essa montagem e suas pendências;
este solver histórico ainda não a representa. Não executar a convergência
antiga como se a montagem tivesse sido adaptada.

## Implementação

- Placa perfurada, perfil W, seis nervuras com os contornos confirmados e
  arruelas em superfícies médias. Malha quadrilateral automática, espessuras
  reais, validação dos jacobianos. Gmsh 4.15.2.
- Flexão DKMQ e membrana de `PyniteFEA==3.2.0` (licença MIT). Solução esparsa
  SciPy/SuperLU, escalonamento diagonal, sem tolerância resistente inventada.
- O adaptador **altera a estabilização de drilling** do elemento: substitui
  molas rotacionais ao solo por penalidade de rotação compatível com o giro
  do campo de deslocamentos, Hughes–Brezzi. Integração 2x2 e gamma/G=0,001,
  parâmetro numérico registrado; não é critério NBR. A opção original
  `pynite_weak` fica apenas para diagnóstico. Seis movimentos rígidos,
  trabalho virtual e equilíbrio de força/momento são testados.
- Ligações soldadas por restrições cinemáticas com offsets geométricos;
  elas preservam a posição real da face superior da placa e das mesas.
  A rigidez individual da garganta ainda não é modelada.
- Arruelas perfuradas com sobreposição soldada vinculada à placa. A força
  axial do chumbador é distribuída na região de apoio da porca. Área
  amostrada e centro da força são registrados. Porca rígida e haste sólida
  não são reproduzidas pelo conector axial.
- Molas axiais com E*A/L explícitos, escolhidas bilateral ou somente tração.
  Não escolher a condição de compressão de um projeto pela configuração
  sintética. A montagem real da porca/arruela define essa condição.
- Contato unilateral: minimização da energia elástica por Newton com busca
  de passo. Resultados incompletos não são aceitos. O contato não é uma
  análise linear por superposição de N, M e V.
- Cortante: opção histórica **ideal sem deslizamento**, nas regiões comprimidas.
  Faz referência à idealização de restrição no plano descrita pelo IDEA.
  Não é um algoritmo de escorregamento local de Coulomb. O diagnóstico
  informa V/(mu*C) com mu=0,45 do caso comparativo; isso não é aprovação.
  Sem caminho de cortante explicitamente selecionado, V não é descartado.
- Nova opção explícita `coulomb_penalty`: contato normal e atrito local
  acoplados, retorno ao limite mu*p, memória de escorregamento por incremento
  e tangente de Newton não simétrica. O ponto aberto não transmite cortante.
  Coeficiente e rigidez tangencial são registrados; mu=0,45 é dado do caso
  sintético comparado ao sólido, não um valor universal atribuído a projetos.
  A razão entre penalidades é parâmetro numérico, submetido a sensibilidade.
  Um preditor de aderência inicia o cálculo; suas reações são descartadas.
  O preditor de carga proporcional também exige novo equilíbrio completo.
- Opção numérica `--reuse-linear`: reutiliza uma fatoração LU como
  precondicionador GMRES dos sistemas de Newton seguintes. Confere o resíduo
  da matriz corrente e refatora quando necessário; não afrouxa o equilíbrio.
  Fatorações, iterações e tempos ficam registrados. A opção permanece
  explícita e não altera materiais, contato, vínculos ou ações.
- Montagem esparsa em arrays numéricos pré-alocados, sem criar um objeto
  Python por coeficiente. A ordem dos elementos e a soma de contribuições
  são preservadas. Somente zeros exatos são eliminados; não se truncam
  pequenos coeficientes nem se altera a matriz física.
- Opção `--initial-run`: transfere deslocamentos de um caso concluído como
  estimativa inicial. Exige a mesma malha de aço, geometria, materiais,
  ações e parâmetros de contato. Permite refinar somente o apoio Hex8,
  interpolando suas translações com funções trilineares e sem extrapolar.
  As forças e a história de deslizamento não são transferidas. A história
  começa em zero e todos os incrementos precisam satisfazer novamente as
  equações de equilíbrio. A estimativa não substitui a solução.
- Recuperação das forças das restrições, ações por componente e esforços
  de membrana, flexão e cisalhamento nos pontos de Gauss, sem suavização
  entre chapas. O nó comum entre duas soldas permanece identificado;
  não é atribuído arbitrariamente a uma solda para aprová-la.

## Duas representações do apoio examinadas

`winkler`: coeficiente de compressão informado. O diagnóstico usa a Eq. 3.5
de Hassan (2022), com conversões SI verificadas e **Aeff fixada na área bruta
da placa somente para o diagnóstico**. Não equivale à área efetivamente
comprimida durante levantamento. O graute e o deslocamento da extremidade
enterrada da haste não aparecem nessa idealização inicial.

`coupled`: bloco e graute elásticos com poucos elementos Hex8 e os vínculos
exteriores do DG1 Apêndice D. Aço continua em cascas. A extremidade inferior
do conector axial acompanha o deslocamento médio do concreto na área
circular da haste; a pressão e o apoio tangencial são transmitidos ao
graute por interpolação. O contato normal usa penalidade numérica explícita
(`fator * E_graute / t_graute`), cuja penetração e sensibilidade são medidas.
O bloco serve à transferência de esforços; não se dimensiona concreto armado.
Essa malha Hex8 não reproduz os furos das hastes no graute/bloco, presentes
na comparação sólida. Essa diferença geométrica permanece identificada;
as duas idealizações não são equivalentes em todos os detalhes locais.

O Hex8 usa integração completa 2x2x2 e elasticidade isotrópica convencional;
compressão uniforme, energia de deformação afim e movimentos rígidos têm
testes independentes. A malha grosseira desse bloco precisa de refinamento
para demonstrar as forças. Não é uma calibração forçada para coincidir com
uma única força do modelo sólido.

## Reprodução

Instalar as dependências de `requirements.txt` em ambiente separado.

```bash
python -m tools.base_shell.diagnostic --case stiffened_nmv --mesh-size 10 \
  --foundation coupled --foundation-size 30 --penalty-factor 1000 \
  --contact-model coulomb_penalty --friction-coefficient .45 \
  --tangent-ratio .001 --load-increments 4 \
  --output-dir /caminho/diagnostico
python -m pytest -q tests/test_base_shell.py
```

Casos sintéticos: `tension`, `stiffened_nm`, `stiffened_nmv`. A geometria é a
do teste compacto anterior, não uma base real nem um padrão para projetos.
N=40 kN de compressão, M=3 kN.m e V=2 kN no caso NMV; tração de 40 kN no
caso `tension`. NM tem V=0 explicitamente. Todos recebem ações já majoradas.

Saídas: entradas/versões e malha em `model.json`, resultados e limitações em
`result.json`, deslocamentos/ações nodais em `fields.npz`, esforços locais
da placa em `plate_gauss.json`, ações de contorno das nervuras em
`rib_actions.json`, progresso em `progress.json`. A execução apaga saídas
antigas antes de começar. A solução anterior é reaproveitada nas mudanças
de contato, mantendo o mesmo critério de equilíbrio.
Uma sequência cíclica de estados de contato interrompe o diagnóstico;
o histórico fica registrado como falha, sem aceitar forças parciais.
Essa detecção pertence à opção histórica de aderência rígida. A opção
Coulomb usa resíduos de equilíbrio e limites locais, sem alternar restrições
cinemáticas rígidas durante a solução final. As falhas históricas são mantidas.

`sections.py` integra membrana, cortante e momento em cortes da superfície
média, com forças e momentos em eixos físicos globais. Cortes sobre uma
aresta não são contados duas vezes. Testes independentes cobrem esforço axial,
momento, cortante, rotação espacial e integração de campos afins sólidos.
`compare_sections.py` compara saídas concluídas sem alterar seus arquivos;
integra o campo sólido na espessura física e numa grade declarada. Cortes
que passam em furos são rejeitados, não completados com material fictício.
Também é preciso refinar essa integração, separadamente da malha da análise.

```bash
python -m tools.base_shell.compare_sections --shell-dir /caminho/cascas \
  --solid-dir /caminho/solido_concluido --solid-model /caminho/mesh.json \
  --solid-mesh /caminho/model.msh --cuts-x -45 0 45 --cell-size 2.5 \
  --output /caminho/comparacao.json
```

Os cortes acima pertencem ao caso sintético compacto. Não são posições de
verificação automaticamente atribuídas a uma base de projeto. O registro
`docs/BASE_SHELL_CONTACT_VALIDATION_20261128.json` guarda a continuação dos
diagnósticos de contato e cortes; o registro histórico anterior é preservado.

## Continuação de malha e retomada numérica — 29/11/2026

Para usar os deslocamentos de um caso já concluído no refinamento do apoio,
acrescentar `--initial-run /caminho/apoio_anterior` ao comando de diagnóstico.
O campo usado, o modelo e o resultado de origem recebem hashes no novo
`model.json`. Nas novas saídas, `fields.npz` também tem hash registrado em
`result.json`; uma troca do campo é rejeitada pelo leitor. Resultados antigos
continuam legíveis, com a ausência dessa conferência explicitamente indicada
na comparação. Não são promovidos a resultados resistentes qualificados.

`mesh_study.py` compara somente execuções concluídas e equilibradas. Registra
as quatro forças individualmente, esforços de membrana/cortante/momento nos
cortes declarados, comprimentos materiais dos cortes, áreas discretizadas,
versões, hashes e diferenças sucessivas. Rejeita mudanças nos dados físicos
ou parâmetros de contato. Não escolhe uma malha aceitável, não extrapola
esforços e não aplica uma tolerância resistente implícita.

```bash
python -m tools.base_shell.mesh_study \
  --runs /caminho/apoio20 /caminho/apoio10 /caminho/apoio7p5 \
  --cuts-x -45 0 45 --output /caminho/estudo.json
python -m pytest -q tests/test_base_shell.py tests/test_base_shell_mesh_study.py
```

Os testes novos incluem soma independente de matrizes com DOFs coincidentes,
campo afim tridimensional no Hex8, rejeição de extrapolação e célula ausente,
comparação de cortes com solução analítica, rejeição de casos incompletos ou
campos trocados e reinicialização do Coulomb com deslizamento parcial e uma
estimativa deliberadamente perturbada. A mesma história incremental é
recuperada após reequilibrar. Isso valida funcionalidades numéricas, não a
resistência de uma base.

Na continuação de 29/11, apoios de 20/10 mm concluíram; o de 7,5 mm com
estimativa transferida não convergiu no orçamento de 600 s e foi interrompido
sem saída aceita. A tentativa de 5 mm também não produziu solução completa.
Portanto, ainda não se demonstrou que a opção de transferência resolve o
refinamento dessa base. O limite interno de tempo é checado entre iterações;
uma fatoração em curso pode ultrapassá-lo e exigir interrupção externa.
Detalhes e falhas permanecem em `docs/BASE_SHELL_MESH_STUDY_20261129.json`.

## Limites para liberar no app

A redução do tempo e a solução numérica não qualificam a resistência.
Concluir a comparação das forças, os momentos/cortes da placa, as ações
das nervuras/soldas e o domínio dos conectores. A referência sólida também
continua diagnóstica, sem refinamento qualificado; não é uma verdade exata.
Os ensaios recebidos permanecem disponíveis para a validação externa.
Conservar cálculo analítico NBR para os detalhes cobertos pelo seu domínio.

## Fontes rastreáveis

- Pynite, placas e Quad3D DKMQ: https://pynite.readthedocs.io/en/stable/plate.html
  e https://github.com/JWock82/Pynite . Dependência importada, não redistribuída.
- Hughes & Brezzi (1989), *On drilling degrees of freedom*, DOI
  https://doi.org/10.1016/0045-7825(89)90124-2 , formulação deslocamento/rotação.
- R. Kouhia, Tampere University, *FEM advanced course, lecture 8*, seção de
  drilling: https://webpages.tuni.fi/rakmek/fem_adv/slides/fem_adv_lect_08.pdf .
- Hassan (2022), seção 3.3, páginas impressas 53–56 (PDF 61–64):
  https://escholarship.org/content/qt3fz0b8mh/qt3fz0b8mh.pdf . As propriedades
  elastoplásticas não governam os casos elásticos examinados nessa seção.
- IDEA, cascas: https://www.ideastatica.com/support-center/plate-model-and-mesh-convergence
- IDEA, apoio e transferência de cortante: https://www.ideastatica.com/support-center/concrete-block
- Abaqus, documentação oficial da formulação de atrito:
  https://docs.software.vt.edu/abaqusv2026/English/SIMACAETHERefMap/simathe-c-coulombfric.htm
  e https://docs.software.vt.edu/abaqusv2026/English/SIMACAEITNRefMap/simaitn-c-friction.htm .
  Fonte constitutiva/numérica; implementação própria, sem copiar um solver
  proprietário nem transportar seus critérios resistentes para a NBR.
- AISC DG1 3ª ed., Apêndice D, arquivo fornecido, já identificado em
  `docs/BASE_FIXED_DG1_ASSESSMENT.md`.
- SciPy, solução iterativa e fatoração esparsa:
  https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.gmres.html
  e https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.splu.html .

Estas referências fundamentam o modelo complementar, sem importar
automaticamente coeficientes de resistência ou limites plásticos para a NBR.
