# Modelo local de base — desenvolvimento

Não faz parte do pacote Streamlit. Não fornece aprovação estrutural.

**Retomada de 30/11/2026:** o usuário definiu porca de nivelamento, grout
envolvendo as hastes com contorno a 45° e folga zero somente no contato da
análise. V apenas por contato haste–furo, sem arruelas soldadas, ou por barra.
`LocalBase.prepare_contact()` distingue essas informações da geometria de
fabricação. `ContactAssembly`/`current.py` agora implementam sólidos e contatos
da montagem. A rota por barra concluiu três diagnósticos, mas a diferença
local de momentos de 14% ainda impede declarar convergência. O deslocamento
virtual radial haste–furo foi rejeitado por pressões artificiais e erro de
momento. Posteriormente, o usuário autorizou furo ajustado somente no modelo
elástico. O gerador atual ajusta-o à haste modelada na rota pelos chumbadores,
mantendo furo físico nas entradas e áreas líquidas. O contato tem nós
independentes e dispensa `*CLEARANCE`. Resultados anteriores não qualificam
essa nova geometria; a aprovação resistente continua pendente. Quatro execuções
com furo elástico ajustado concluíram e passaram nas conferências de equilíbrio
e recuperação de forças; a convergência dos componentes locais segue pendente.
Resultados atuais em `docs/BASE_FURO_ELASTICO_20261130.md`; histórico em
`docs/BASE_CONTATO_ATUAL_20261130.md`.
Os casos históricos abaixo não qualificam a montagem atual. A preparação
isolada continua rejeitada como entrada do solver: não é uma malha.

Objetivo autorizado: obter a distribuição elástica de esforços na placa,
chumbadores e nervuras, com pressão unilateral de apoio. As ações N/M/V
já são combinadas e majoradas pelo usuário; análise global fica no Robot.
Não adicionar verificações de concreto armado, rigidez global ou outras
tipologias a partir dos programas auxiliares recebidos.

## Ferramentas históricas e infraestrutura comum

- Geometria sólida do W, placa com furos, seis nervuras configuráveis,
  chumbadores externos/internos/mistos, arruelas, graute e bloco informado.
- Malha tetraédrica quadrática C3D10, otimização das regiões curvas e
  rejeição de jacobianos não positivos antes de calcular.
- Interfaces soldadas conformes. Os nós de aço e concreto são separados
  nas interfaces de contato; o fuste do chumbador não fica colado ao bloco.
- Hastes com diâmetro de passo e comprimento informado. Extremidades
  inferiores vinculadas a superfícies circulares no concreto, conforme
  a alternativa do DG1 D.4.1. Sem assumir rigidez infinita da fundação.
- Porca representada por colar elástico de altura e área líquida de apoio
  explicitamente fornecidas. Arruela com furo próprio, ligada à porca/haste.
  Isso é uma idealização declarada, não uma porca hexagonal medida.
- Contato placa–graute com atrito 0,45; arruelas soldadas ou apoiadas
  conforme declaração da montagem. Sem protensão inventada.
- Simetria opcional no plano da alma, somente para geometria simétrica,
  mantendo metade das cargas e registrando o domínio efetivamente modelado.
- Trações distribuídas no topo, com M_topo = M_base − V·H. Integração
  consistente nas faces quadráticas, conferindo N, M e V após discretizar.
- Materiais elásticos e pequenos deslocamentos: não introduzir um novo
  P-delta global pelo trecho numérico de coluna. O contato continua unilateral.
- Execução rastreada por hashes; saída antiga removida antes de calcular;
  resultado incompleto, encerrado, sem vínculo ou sem tempo final é rejeitado.

O arquivo `model.msh` permite inspecionar a geometria antes da separação dos
nós de contato. A conectividade efetiva de análise está em `mesh.json` e
`base.inp`. Não calcular diretamente o MSH como se suas interfaces fossem
soldadas; o exportador separa os corpos e confere que materiais diferentes
não recebem o mesmo elemento.

## Solução e limites atuais

Dependências de desenvolvimento em `requirements.txt`; executável externo
CalculiX 2.24. Binários e fontes recebidos de terceiros não são redistribuídos.

```bash
python -m tools.base_cfe.run --mesh-json /caminho/mesh.json \
  --output-dir /caminho/execucao --executable /caminho/ccx_2.24 \
  --library-dir /caminho/bibliotecas
```

O método `mortar` representa contato normal duro. A alternativa de diagnóstico
`--contact-method penalty` usa o significado documentado de HARD no CalculiX:
aproximação por penalidade, não contato exato. Seu erro de penetração deve
ser medido antes de utilizá-la. O solver iterativo não se mostrou adequado
ao teste com atrito; o adaptador registra a opção usada e não aceita uma
execução que não convergiu.

As verificações de software (equilíbrio das cargas e rejeição de saída antiga)
passaram. Os exemplos oficiais `beam10p` e `testmortar` reproduziram seus
arquivos de referência. Foram concluídos os seguintes diagnósticos próprios:

- `contact_patch.py`: compressão uniforme com C3D10, resposta analítica
  reproduzida por mortar e penalidade, incluindo a complacência da penalidade.
- `lift_patch.py`: pequena placa com duas hastes retangulares e cabeças
  soldadas, totalmente sintética. Tração, compressão com momento e a meia
  geometria em tração concluíram com contato mortar. Forças e momento global
  conferidos. Sem contato, o mesmo modelo atravessa o apoio; essa variante
  é apenas um controle diagnóstico, nunca uma opção de dimensionamento.
- `smoke.py --case tension`: W, placa perfurada, hastes circulares, arruelas,
  graute e bloco, com geometria sintética. Três malhas concluíram com mortar
  e pequenos deslocamentos: 11615, 26948 e 59251 nós. Na malha de 59251 nós,
  a meia base recebe 20 kN e cada haste transmite aproximadamente 10 kN.

- `smoke.py --case stiffened_nmv`: mesmo W sintético, seis nervuras,
  N=40 kN de compressão, M=3 kN·m e V=2 kN. Na malha diagnóstica de fator
  1,5 (27553 nós), os quatro incrementos concluíram em aproximadamente
  351 s. O limite inicial de 300 s interrompeu o primeiro teste em 75%;
  a repetição usou a mesma entrada e critérios, apenas com tempo suficiente.
  Equilíbrio global conferido; resultado continua sem qualificação resistente.

Os fatores de malha 2,5 e 1,5 são **grosseiros, exclusivamente diagnósticos**;
o fator 1 usa o tamanho inicial do adaptador. Eles não constituem uma
qualificação de convergência abaixo do tamanho inicial recomendado. O fator
é registrado no modelo e na execução. Nenhuma tolerância resistente ou de
aceitação do projeto foi escolhida pelo programa.

`results.py` recupera reações e forças nas extremidades vinculadas das hastes,
confere o equilíbrio global e registra deslocamentos e abertura do contato.
`forces.py` integra as tensões dos pontos de Gauss de cada C3D10 para
recuperar forças nodais consistentes por componente. A regra e a ordem dos
pontos foram conferidas no código-fonte oficial do CalculiX 2.24 (gauss.f,
shape10tet.f, resultsmech.f). Trabalho virtual, força e momento foram testados
independentemente. No caso enrijecido, a integração reproduziu as reações
nas hastes (diferenças relativas inferiores a 3e-7) e a ação de apoio obtida
por equilíbrio (resíduo vertical inferior a 0,001 N; momento inferior a
0,11 N·mm). Isso verifica a recuperação de resultantes; não dimensiona a
placa, nervuras ou soldas. Forças em arestas compartilhadas não são atribuídas
arbitrariamente a uma solda individual.

A reação resultante do leito em `results.py` é identificada como **deduzida do equilíbrio**;
não equivale a uma integração independente das pressões. O campo RF do
CalculiX não contém as forças de contato mortar. Não usar esse campo na
superfície da placa para afirmar pressão nula. `SECTION PRINT` extrapola e
promedia tensões; sua resultante não substitui silenciosamente a reação da
haste. Em meia geometria, apenas Fx, Fz e My são reportados para o leito;
as componentes antissimétricas exigiriam incluir as ações no corte.

```bash
python -m tools.base_cfe.contact_patch --executable /caminho/ccx_2.24 \
  --output-dir /caminho/compressao --library-dir /caminho/bibliotecas
python -m tools.base_cfe.lift_patch --case rocking --executable /caminho/ccx_2.24 \
  --output-dir /caminho/levantamento --library-dir /caminho/bibliotecas
python -m tools.base_cfe.smoke --case stiffened_nmv --mesh-factor 1.5 \
  --output-dir /caminho/base --executable /caminho/ccx_2.24 \
  --library-dir /caminho/bibliotecas --timeout 600
```

A execução enrijecida com fator 1 (61786 nós, 34282 elementos) atingiu o
limite de 1200 s após concluir 50% da carga. Seus resultados parciais foram
rejeitados; não há comparação de malha concluída para o caso enrijecido.
Uma tentativa controlada com `ITERATIVE SCALING` e mortar no caso menor
não concluiu sequer o primeiro incremento em 150 s. Para evitar repetir
essa configuração sem evidência, o adaptador restringe mortar a SPOOLES.
Isso é uma restrição desta implementação validada, não uma regra da NBR
nem uma declaração sobre todos os solvers possíveis do CalculiX.

O pós-processador `plate.py` também foi iniciado: reconstrói o campo elástico
dos C3D10 e integra membrana e momentos através da espessura, reportando o
tensor e as direções principais. O MSH serve somente à localização espacial;
a conectividade e os deslocamentos vêm dos nós separados da análise.
Dois testes analíticos de campo elástico e flexão biaxial passaram. Em 30
elementos da placa do caso concluído, a diferença máxima frente às tensões
impressas pelo solver foi 0,00774 MPa (0,0276% da maior norma amostrada).
Amostras com 16 e 32 pontos na espessura foram registradas, sem presumir
convergência ou máximo global. Faltam refinar a integração e a amostragem
espacial antes de usar esses valores em uma verificação resistente.

`run.py` grava automaticamente `diagnostics.json` e `interface_forces.json`
após a solução completa. Equilíbrio e reconstrução de forças devem conferir;
saídas anteriores desses arquivos também são removidas antes de executar.
O total de testes do adaptador e seus pós-processadores nesta etapa é 16.

**Isto ainda não qualifica a base.** Faltam recuperar/conferir as ações nos
componentes enrijecidos, comparar com refinamento e referências e integrar
às verificações existentes. Interface, JSON e Word resumido com duas tabelas
continuam dependendo dessa conclusão. O adaptador não está no pacote
Streamlit; não anunciar a base completa nem iniciar outra família.

## Fontes

- AISC DG1, 3ª edição, Apêndice D: geometria, vínculos, contato e recuperação
  de esforços; não é uma regra de rateio igual entre chumbadores/nervuras.
- Gomez (2010), tese recebida, seção 5.2.1 e 5.4. A montagem experimental
  e as simplificações do modelo publicado são registradas separadamente.
- Manual oficial CalculiX 2.24: C3D10, CONTACT PAIR, SURFACE BEHAVIOR,
  FRICTION, TIE, SECTION PRINT e STEP. Em particular, omitir SURFACE BEHAVIOR
  em mortar significa contato duro; escrever HARD no método de penalidade
  tem significado numérico diferente.

As conversões corretas já foram autorizadas pelo usuário. Não pedir novamente
o ZIP experimental, a tese, aprovação do motor ou decisão de unidades.
