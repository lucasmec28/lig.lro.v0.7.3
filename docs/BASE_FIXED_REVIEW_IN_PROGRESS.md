# Base W engastada — revisão em andamento

## Atualização prevalente — furo elástico autorizado, 30/11/2026

O usuário autorizou ajustar o furo à haste apenas no modelo elástico,
preservando o furo real no desenho e nas verificações. Implementado na
rota pelos chumbadores, com contato normal entre superfícies coincidentes
e nós separados, sem deslocamento virtual radial. A pergunta anterior
está resolvida; não pedir novamente essa autorização.

Quatro execuções N/M/V (fatores de malha 3, 2 e 1) e inversão de M/V concluíram
com equilíbrio e recuperação independente de forças conferidos. A diferença
local de momento, normalizada pelo maior componente, caiu de 11,002% para
7,616%. Os componentes isolados ainda variam mais; convergência não concluída.
Passaram 70 testes. Detalhes em `BASE_FURO_ELASTICO_20261130.md`. Sem alteração do
Streamlit ou necessidade de reboot. Os registros abaixo são históricos.

## Histórico anterior à autorização — contatos e diagnósticos, 30/11/2026

A montagem com porca inferior direta, grout a 45° e rotas separadas de V
foi implementada no adaptador sólido. Três casos sintéticos com barra
concluíram e passaram nas conferências de equilíbrio/recuperação de forças.
A variação local de momentos foi 0,102% ao aumentar a rigidez de contato
em 10 vezes e 14,070% ao refinar a malha: convergência ainda não concluída.
O contato radial com furo real foi rejeitado por pressões artificiais e
erro de momento. A decisão sobre furo ajustado apenas no modelo elástico
está pendente com o usuário. Passaram 68 testes de software.

Detalhes e resultados: `BASE_CONTATO_ATUAL_20261130.md` e
`BASE_CFE_CURRENT_DIAGNOSTICS_20261130.json`. Sem mudança no Streamlit,
sem necessidade de reboot e sem aprovação resistente.

## Histórico — preparação da montagem, 30/11/2026

O usuário retomou a placa de base após o reboot e confirmou porca de
nivelamento, grout envolvendo as hastes com faces externas a 45° e folga
radial zero apenas na análise. O furo real continua no detalhamento e na
geometria resistente. Definição completa em `BASE_CISALHAMENTO_ESCOPO.md`.

Implementada a preparação `LocalBase.prepare_contact()`, com separação
entre folga física e contato, verificação do contorno do grout no bloco e
preservação das ações. Confirmada montagem sem arruela inferior, com porca
e grout em contato direto com a placa.
Não há nova solução FE: a saída é rejeitada pelo solver histórico, que
ainda contém atrito e não representa esta montagem. Faltam implementação
do contato, validação e convergência antes da integração ao Streamlit.
Os registros de pausa abaixo são históricos e foram superados pela retomada.

Validação desta preparação: **54 testes passaram** em
`test_base_local_contact.py`, `test_base_local_geometry.py` e `test_base_cfe.py`.
Incluem a distinção diâmetro nominal/diâmetro de passo/furo real, preservação
de N/M/V, quatro limites do contorno do grout, ausência de migração das
opções históricas e rejeição da preparação pelo solver antigo. Esses testes
não demonstram convergência nem resistência da base.

Confirmação posterior de 30/11: porca inferior em contato direto com a placa,
sem arruela, e grout também em contato direto. A preparação foi atualizada
para esse padrão, com folga normal inicial zero nos dois contatos e áreas
de apoio separadas. A pendência sobre a existência de arruela foi resolvida;
as dimensões da porca e a implementação do contato ainda são necessárias.
Os mesmos 54 testes foram executados novamente após a alteração.

## Correção de escopo — cisalhamento sem contribuição do atrito, 30/11/2026

O usuário definiu somente duas opções: chumbadores por contato das hastes
nos furos da placa, sem arruelas soldadas, ou barra de cisalhamento.
A especificação prevalente está em `BASE_CISALHAMENTO_ESCOPO.md`.

Os casos históricos com atrito/aderência e arruelas vinculadas à placa não
representam essas opções e não podem qualificá-las. Não basta zerar o
coeficiente de atrito: o protótipo com conectores axiais ainda precisa de
um caminho de V correspondente à opção escolhida. A ausência de atrito em
um código externo não é limitação para o escopo corrigido. Nesta etapa
houve somente correção documental, sem novas simulações ou alteração do
motor; mantida a pausa da base e a revisão da end plate de momento.

## Histórico — pausa por orientação do usuário, 30/11/2026

O usuário solicitou pesquisar implementações Python e referências Ansys ou
SolidWorks para evitar novas tentativas dispendiosas, autorizando avançar à
próxima ligação se não houvesse um caminho claro. A pesquisa identificou
referências úteis, mas não uma substituição direta demonstrada para o
conjunto local em revisão. Resultado e fontes em
`BASE_REUSO_PESQUISA_20261130.md`.

A base foi pausada, **sem conclusão, aprovação resistente ou integração ao
Streamlit**. Nenhuma nova simulação foi executada nesta etapa. A próxima
família retomada é a end plate de momento. Esta orientação de 30/11
substitui a restrição de não iniciar outra família registrada no histórico
abaixo; não transforma as pendências numéricas em resultados aceitos.

## Continuação — refinamento do apoio e retomada numérica, 29/11/2026

Retomada no ramo `codex/w-splice-biaxial-r01`, a partir de `27058dc`.
O domínio da emenda N/M forte/V e a ordem das famílias foram preservados.
Esta etapa mantém o trabalho na distribuição local da base W engastada.

Implementações concluídas:
- Montagem esparsa em arrays, mantendo a soma de contribuições e sem truncar
  coeficientes pequenos. Um teste isolado com 3.500 matrizes de 24 DOFs
  reduziu o pico de memória do processo de 389.196 para 151.728 KiB.
  Tempos isolados: 1,024 s e 0,038 s. Esses números não representam o tempo
  do cálculo completo nem o desempenho do Streamlit.
- `mesh_study.py`: comparação rastreável de execuções concluídas, com ações
  individuais dos chumbadores e cortes da placa. Cargas, materiais, geometria
  e contato diferentes são rejeitados. Não escolhe automaticamente malha,
  tolerância de convergência ou esforço resistente.
- `--initial-run`: estimativa de deslocamentos de um cálculo concluído,
  com a mesma malha de aço e interpolação trilinear do apoio. Não importa
  forças nem história de atrito; cada incremento reequilibra desde história
  nula. Os arquivos da origem são protegidos contra sobrescrita.
- Hash do campo de deslocamentos nas novas saídas. O leitor rejeita campos
  trocados e resultados incompletos; a ausência desse hash nas saídas antigas
  fica identificada.

**49 testes passaram** na suíte de cascas, sólidos e novas funcionalidades.
Incluem campo afim Hex8, transferência sem extrapolação, soma independente
de matrizes, comparação com seção analítica e reinicialização perturbada com
deslizamento parcial. São testes numéricos, não aprovação resistente.

O caso sintético NMV, cascas de 6 mm, reproduziu os resultados anteriores:

| Malha do apoio | Tração média/barra | Compressão média/barra | Vz em x=45 mm | My em x=45 mm |
|---|---:|---:|---:|---:|
| 20 mm | 4,1616 kN | 1,7569 kN | 11,7048 kN | -147,7796 kN.mm |
| 10 mm | 4,1228 kN | 1,7257 kN | 15,7008 kN | -155,1635 kN.mm |

O caso de 10 mm repetido a partir de seu próprio campo concluído retornou
as mesmas forças, com diferença inferior a 1e-9 N, e equilíbrio em todos os
quatro incrementos. Os 4,94 s dessa repetição utilizam uma solução já pronta;
não são tempo de solução de um novo projeto ou de uma nova malha.

A tentativa com apoio de 5 mm (131.721 DOFs no preditor) não produziu
resultado completo; a sessão devolveu código 137 ao solicitar interrupção.
A causa desse retorno não foi isolada. O início a frio de 7,5 mm foi
interrompido intencionalmente para examinar a estimativa transferida.
Com essa estimativa, o caso de 7,5 mm chegou à iteração 9 do primeiro
incremento de 25%, com resíduo relativo 1,6871, muito acima de 1e-8.
A execução foi interrompida externamente após exceder o orçamento de 600 s.
O limite interno é conferido entre iterações e não interrompe uma operação
linear em curso. Nenhuma dessas tentativas foi aceita como solução.

Assim, a transferência está testada em campos analíticos, atrito com
deslizamento parcial e repetição da base na mesma malha; a convergência
da base com apoio refinado de 7,5/5 mm **não foi demonstrada**. O próximo
trabalho permanece no custo/robustez da solução esparsa e no refinamento
local, antes da integração resistente. Não acrescentar novas verificações
ou iniciar outra família para contornar essa pendência.

O refinamento segue necessário: a variação das forças dos chumbadores abaixo
de 2% não elimina a diferença local de cortante na placa. A comparação com
o sólido e os ensaios externos ainda não foi qualificada. Nenhuma resistência
nova foi liberada, nem outra família iniciada. O pacote Streamlit permanece
inalterado. Registro: `BASE_SHELL_MESH_STUDY_20261129.json`.

## Continuação — atrito e esforços locais, 28/11/2026

Implementado contato local de Coulomb com aderência elástica, deslizamento,
liberação ao abrir e tangente acoplada não simétrica. Coeficiente 0,45 e
penalidades pertencem ao caso sintético comparativo; não foram atribuídos
como valores universais aos projetos. A formulação está rastreada à
documentação constitutiva do Abaqus, sem importar critérios resistentes.
O preditor de aderência apenas inicia a solução; suas reações não são
aceitas como resultado. Cada incremento exige equilíbrio independente.

A malha que ciclava com aderência rígida agora concluiu com Coulomb.
Quatro e oito incrementos reproduziram as forças do caso proporcional.
A sensibilidade da razão de penalidade tangencial de 0,001 para 1 mudou
a tração média em aproximadamente -0,45% e a compressão em -1,69% no caso
com cascas de 10 mm e apoio de 20 mm. Isso é sensibilidade numérica,
sem tolerância resistente adotada por inferência.

**41 testes passaram**: solução analítica, movimentos rígidos, contato,
tangente de atrito por diferenças finitas, descarregamento/abertura,
equilíbrio, cortes em eixos físicos e integração sólida independente.
Inclui os testes anteriores de sólidos; não equivale à validação externa.

Caso sintético NMV, apoio Hex8 de 20 mm, razão tangencial 0,001:

| Tamanho de casca | Cascas | Tração média por barra | Compressão média por barra |
|---|---:|---:|---:|
| 10 mm | 1904 | 4,1024 kN | 1,6954 kN |
| 6 mm | 4504 | 4,1616 kN | 1,7569 kN |
| 4 mm | 8968 | 4,1645 kN | 1,7748 kN |

Dois últimos tamanhos: +0,071% na tração e +1,015% na compressão.
A referência sólida grosseira permanece em 3,9674/1,9159 kN; portanto,
a comparação entre modelos ainda difere, mesmo com forças menos sensíveis
à malha do aço. O sólido também não é uma referência convergida exata.

A opção numérica de reaproveitamento LU/GMRES confere o resíduo da matriz
corrente e refatora se necessário. No caso de 10 mm reproduziu as forças
com diferença inferior a 0,000001 N. A malha de 4 mm concluiu em cerca de
290 s de parede, inclusive pós-processamento, após a tentativa anterior
com fatorações diretas atingir o limite de tempo. As falhas permanecem
registradas; não se aceitou resultado parcial. Não prometer esse desempenho
no Streamlit, nem atribuir toda a diferença de tempo a uma causa isolada.

Cortes agora integram N, V e M em eixos físicos, na espessura real do
sólido e na superfície média das cascas. Refinar a integração sólida
(grade de 5 para 2,5 mm) mudou pouco os componentes principais, mas não
refina a malha da análise sólida. No corte x=+45 mm, as cascas de 4 mm
dão Vz=11,601 kN e My=-151,221 kN.mm; o sólido dá 16,967 kN e
-152,812 kN.mm. A membrana Fx é 6,770 contra 2,424 kN. A concordância
mais próxima do momento não elimina as diferenças de cortante e membrana.
Os demais cortes, inclusive a sensibilidade nas bordas, estão registrados.

O apoio de 10 mm também concluiu, com cascas de 6 mm, em aproximadamente
397 s de parede. Em relação ao apoio de 20 mm com as mesmas cascas,
a tração média variou -0,931% e a compressão -1,779%. Porém, no corte
x=+45 mm, Vz mudou de 11,705 para 15,701 kN, My de -147,780 para
-155,164 kN.mm e Fx de 6,026 para 4,975 kN. Portanto, o apoio mais
grosseiro ainda influencia significativamente a distribuição local,
mesmo quando as forças dos chumbadores variam pouco. O resultado mais
refinado continua diferente do sólido, principalmente em membrana;
não se escolheu a malha pelo resultado que mais se aproxima da referência.

Ações das seis nervuras foram comparadas entre malhas. O canto compartilhado
continua separado, sem atribuição arbitrária à solda da raiz ou do pé.
Diferenças de idealização identificadas: conector axial versus haste/porca
sólidas, apoio Hex8 sem os furos das hastes e transferência por offsets
rígidos nas junções. São diferenças do modelo; não foi demonstrado que
uma delas, isoladamente, explica os desvios locais.

**Base ainda em desenvolvimento, sem aprovação resistente nova e sem
implantação no Streamlit.** Faltam fechar a recuperação/qualificação das
solicitações locais e reproduzir a montagem dos ensaios externos recebidos
(arruelas apoiadas/porcas de nivelamento diferem do caso soldado sintético).
Não falta reenvio dos documentos. Nenhuma família seguinte foi iniciada.
Registro desta continuação: `BASE_SHELL_CONTACT_VALIDATION_20261128.json`.
O histórico abaixo é preservado e descreve etapas anteriores.


## Motor de cascas autorizado — 28/11/2026

Publicação: código e testes enviados ao ramo `codex/w-splice-biaxial-r01`,
commit `74877e802b362d34fb128b9c2334b3dcd845ef26`, árvore
`4bab4bab89d49745d23abdafa3bbd538c4975139`. Não houve implantação no Streamlit.
A revisão automática bloqueou a atualização deste documento, mesmo após
conferir seu texto anterior público e o registro de autorização. Motivo:
autorização considerada insuficiente para publicar esta versão completa
das notas e diagnósticos. Em 28/11/2026, o usuário respondeu "Autorizo" ao
pedido explícito para publicar as notas técnicas, o README e o registro dos
diagnósticos no mesmo ramo. Esta atualização reúne essa documentação,
a fila e a correção de páginas da avaliação DG1. A autorização para publicar
não equivale à validação estrutural nem à implantação no Streamlit.

Após comparar confiabilidade e velocidade, o usuário autorizou a recomendação
de manter o cálculo analítico no domínio NBR e desenvolver cascas/componentes
para o conjunto enrijecido. Implementação em `tools/base_shell`, independente
do pacote Streamlit. Aço em cascas, offsets físicos, seis nervuras, arruelas
perfuradas, chumbadores axiais e contato unilateral. O apoio foi examinado
como Winkler e como pequeno bloco/graute elástico; este último também move
a extremidade enterrada do chumbador. Não se acrescentou dimensionamento
de concreto armado nem se iniciou outra ligação.

O adaptador usa DKMQ/membrana do Pynite 3.2.0 e substitui sua estabilização
rotacional ao solo por penalidade de giro compatível Hughes–Brezzi. O motivo
foi o momento artificial observado na formulação original. Movimentos
rígidos, equilíbrio, flexão/cisalhamento analíticos, restrições com offsets,
contato e apoio Hex8 têm testes independentes. **30 testes passaram** na
suíte combinada de cascas e adaptador sólido; isso não qualifica resistências.

Caso sintético N=40 kN, M=3 kN.m, V=2 kN, quatro chumbadores e seis nervuras:

| Modelo diagnóstico | Tempo observado | Tração por barra | Compressão por barra |
|---|---:|---:|---:|
| Sólidos, meia geometria, malha grosseira | 351 s | 3,967 kN | 1,916 kN |
| Cascas + bloco elástico, geometria inteira | 28 s | 3,969 kN (média) | 1,676 kN (média) |

A segunda linha inclui 1904 cascas, 2724 nós totais e solução anterior
reaproveitada entre estados de contato. Antes dessa otimização foram 62 s,
com as mesmas forças. Os tempos não são promessa de desempenho no app.
As malhas e idealizações das hastes não são idênticas; o modelo sólido
também não tem refinamento qualificado. Tração difere aproximadamente
0,05%, mas compressão difere -12,5%. Não declarar concordância global.

O apoio Winkler com ponta da haste fixa produziu compressões muito maiores;
isso identificou a influência da representação do apoio. A inclusão do
bloco deformável não encerra a validação. No apoio refinado para 20 mm e
na sensibilidade da penalidade apareceram ciclos de contato normal/tangencial.
O algoritmo agora detecta repetição, interrompe e registra falha; não
aceita forças parciais nem repete indefinidamente. O cortante deste
diagnóstico usa aderência ideal nas regiões comprimidas, sem resolver
escorregamento local de Coulomb.

Forças locais de membrana, flexão e cisalhamento são recuperadas nos pontos
de Gauss; ações de nervuras preservam os cantos compartilhados sem partilha
arbitrária entre soldas. Faltam resolver os ciclos, conferir refinamento e
ações por componente e confrontar os ensaios recebidos antes de integrar
a aprovação resistente. Fontes, reprodução e limites em
`tools/base_shell/README.md`; valores, versões e hashes em
`BASE_SHELL_DIAGNOSTICS_20261128.json`. Nenhuma resistência nova foi liberada.

## Continuação de 28/11/2026 — levantamento e hastes

O caminho numérico que concluiu usa C3D10, materiais elásticos, contato
mortar e pequenos deslocamentos. Os quatro incrementos de carga chegam
a 100%. Não se atribui a solução a uma causa única comprovada dos problemas
anteriores: formulação de contato, cinemática, tamanho de malha e tempo
foram examinados em etapas distintas.

O pequeno conjunto de diagnóstico `lift_patch.py` (7094 nós) concluiu em
tração e em compressão com momento. A versão com simetria (3770 nós) também
concluiu. São hastes retangulares e cabeças soldadas sintéticas, não a
geometria de um projeto. A abertura e o contato coexistem no caso de momento.
Forças e momento globais equilibraram as ações aplicadas. Os resultados
nodais de abertura são diagnósticos: mortar impõe contato em sentido fraco;
uma penetração nodal isolada não é uma verificação resistente.

O caso sintético com W, hastes circulares e arruelas também concluiu:

| Fator de malha | Nós | Elementos | Tração A2 (N) | Tração A4 (N) | Uz máximo no topo (mm) |
|---|---:|---:|---:|---:|---:|
| 2,5 — grosseira | 11615 | 6000 | 9997,536 | 10002,465 | 0,104378 |
| 1,5 — grosseira | 26948 | 14164 | 10002,516 | 9997,484 | 0,106177 |
| 1,0 — inicial | 59251 | 32660 | 9999,773 | 10000,227 | 0,107373 |

São meia geometria e 20 kN aplicados; a base completa tem quatro barras e
40 kN de tração. O contato está aberto nesse caso. Os fatores maiores que
1 são apenas diagnósticos e não cumprem o tamanho inicial adotado a partir
do DG1 D.5. Essa sequência ainda não é um estudo de refinamento abaixo da
malha inicial, nem se adotou uma tolerância de aceitação resistente.

A recuperação de forças das hastes utiliza as reações de seus vínculos,
sem trocar silenciosamente por tensões nodais extrapoladas. O equilíbrio
é conferido com as reações do bloco. A resultante do leito, quando obtida
por equilíbrio do aço, recebe essa identificação explícita; a integração
de pressões e a recuperação de momentos na placa ainda não estão prontas.

O caso sintético com seis nervuras também concluiu sob N=40 kN (compressão),
M=3 kN·m e V=2 kN: 27553 nós, 14601 elementos, malha diagnóstica fator 1,5.
Foram quatro incrementos e aproximadamente 351 s. A primeira execução, com
limite de 300 s, parou em 75%; a repetição manteve a mesma malha, cargas e
critérios. A meia geometria equilibrou 20 kN, 1 kN e 1,5 kN·m.

`forces.py` recupera forças nodais consistentes integrando as tensões nos
pontos de Gauss. A regra/ordem foram conferidas no código oficial do solver
2.24. Além do teste independente de trabalho virtual, as forças das duas
hastes reproduziram RF com diferença relativa inferior a 3e-7; a resultante
de apoio integrada diferiu do equilíbrio em menos de 0,001 N e 0,11 N·mm no
plano analisado. Não atribuir forças de arestas compartilhadas a soldas
individuais nem transformar essa conferência em aprovação das nervuras.

Validação de software desta continuação: os sete testes anteriores do
adaptador, três de leitura/resultantes e dois da integração passaram (12 no total).
Foram preservados os resultados incompletos como falhas, sem aprová-los.
A interface Streamlit e o pacote de produção permanecem inalterados.

### Limite observado na malha enrijecida e pós-processamento

A malha enrijecida de fator 1 tem 61786 nós e 34282 C3D10. Com o mesmo
modelo físico, terminou apenas os incrementos de 25% e 50% antes do limite
de 1200 s. Não se aceitou saída parcial. A alternativa iterativa, no caso
menor já resolvido por SPOOLES, não concluiu o primeiro incremento em
150 s; não foi adotada como solução. O adaptador impede repetir combinações
mortar/solver iterativo não validadas. O desempenho do modelo mais fino
continua pendente; não iniciar novas famílias de ligações.

`plate.py` integra os esforços de membrana e os momentos por unidade de
largura da placa e informa suas direções principais. A conectividade usada
é a efetiva da análise, não os nós ainda unidos do arquivo de prévia. Dois
testes analíticos adicionais passaram; o campo foi comparado com os pontos
de Gauss de 30 elementos do caso enrijecido concluído. Diferença máxima:
0,00774 MPa, equivalente a 0,0276% da maior norma de tensão amostrada.
Isso verifica a implementação do campo, não o máximo global nem a resistência.
As seis posições amostradas com ordens 16/32 ainda não são uma discretização
qualificada da placa. Valores e hashes estão em `BASE_CFE_DIAGNOSTICS_20261128.json`.

A recuperação de resultantes das interfaces agora é automática após o solver;
saídas antigas são descartadas. Total desta revisão: 16 testes passaram.
Permanecem pendentes a convergência para N/M/V enrijecido, a comparação com
os ensaios recebidos, os momentos/cortes necessários às verificações e a
integração final no aplicativo. Nenhum critério normativo ou escopo de
concreto armado foi acrescentado nesta etapa.

## Registro anterior de 28/11/2026 — benchmark recebido

### Publicação desta etapa

Modelo genérico e testes publicados no ramo `codex/w-splice-biaxial-r01`,
commit `2ef5407230ceec629ebae772dd70d5da2034f5a6`, árvore
`2670bfdc4c14b1925c8524bf4ac22b00f37b6084`, conferidos após fetch.
Somente `tools/base_cfe/*` e `tests/test_base_cfe.py` foram enviados.

A publicação inicial das notas derivadas dos arquivos fornecidos foi
bloqueada pela revisão automática, por falta de autorização específica.
Em 28/11/2026, após informado desse bloqueio, o usuário respondeu
"Eu autorizo". A autorização abrange a publicação destas notas técnicas e
da auditoria no mesmo ramo de revisão do GitHub. Esta atualização incorpora
também a política de unidades do comparador, preservada até então no ramo
local `codex/base-cfe-local-source-notes-20261128`.
A autorização de publicação não equivale à validação do modelo estrutural.

No registro inicial acima, nenhuma tentativa da base tinha concluído.
A continuação de 28/11/2026 descrita a seguir superou essa etapa numérica.
Isso não equivale à qualificação resistente nem à conclusão do aplicativo.

### Diagnóstico isolado do contato quadrático — 28/11/2026

O teste reproduzível `tools/base_cfe/contact_patch.py` usa dois blocos em
compressão uniforme, com 810 nós e 384 elementos C3D10. Materiais e dimensões
são sintéticos; Poisson zero elimina o efeito de confinamento para permitir
comparação direta com a solução analítica de duas barras em série.

As duas formulações concluíram os quatro incrementos. Carga aplicada e reação
vertical: 10000 N. Deslocamento analítico: 0,001433333333 mm. Resultado mortar:
0,001433333 mm, compatível com a precisão de impressão. Resultado por penalidade:
0,001433733 mm; a diferença de aproximadamente 0,027884% corresponde à
complacência de contato prevista por q/K, com K=10000000 N/mm³ identificado
no log do solver. O script confere ambas as respostas e retorna falha se não
concluir ou não reproduzir a solução analítica pertinente.

Este teste resolve a dúvida sobre o contato C3D10 em compressão uniforme,
mas não testa separação, ancoragem, nervuras nem resistência da ligação. A
causa da dificuldade no conjunto ainda não foi isolada. Próximo diagnóstico:
montagem com separação e chumbadores, antes de reinserir as nervuras. São
testes internos do motor, sem ampliar as verificações estruturais do app.

O usuário enviou `benchmark-data.zip`. Não solicitar novamente esse ZIP.
A auditoria, o mapeamento das quinze curvas e as divergências de unidades
estão em `BASE_BENCHMARK_AUDIT.md`. Importador e comparador implementados
em `tools/base_benchmark.py`; 14 testes passaram, incluindo leitura do
arquivo recebido. Isso não é uma simulação da base nem qualificação do
motor. O usuário determinou usar conversões corretas e preservar o método
da referência. A tese completa de Gomez foi recebida; pedestal e montagem
foram conferidos visualmente. Não pedir novamente o PDF nem aprovação das
conversões. Conflitos de concreto nos casos 4/7 permanecem rastreados, sem
impedir o desenvolvimento ou a utilização dos demais casos.
O pacote de produção e o Streamlit não foram alterados nesta etapa.

27/11/2026. End plate rotulada R03 e end plate de momento R01 concluídas e
publicadas. Esta revisão ainda NÃO foi empacotada nem publicada no Streamlit.

## Ordem após a emenda e o reboot

1. Finalizar a base W engastada.
2. Revisar chapa de cabeça engastada / end plate de momento.
3. Duas talas para alma de coluna e de viga; planilha como referência auxiliar.
4. Base W rotulada e demais famílias solicitadas.
5. Aprofundar K do recorte W–gusset–W no fim da fila. O usuário adotou K=2,0
   como hipótese de projeto; não é um K prescrito pela NBR.

A emenda W N/M forte/V foi concluída antes desta retomada (árvore affd28a).
O usuário autorizou avançar à próxima ligação assim que a anterior terminar,
sem pedir autorização a cada etapa. Não iniciar outra família antes disso.

## Geometria confirmada — sem dúvidas pendentes sobre as nervuras

Fonte: esclarecimentos do usuário em 27/11/2026.
- Seis nervuras no conjunto, três por mesa.
- Duas no plano da alma: uma além da face externa de cada mesa.
- Quatro paralelas às mesas: prolongamentos laterais da própria mesa,
  uma em cada extremidade de cada mesa.
- Quatro opções: nenhuma; alma; mesa; alma e mesa.
- Espessura e altura independentes por família ativa.
- Espessura sugerida: primeiro valor comercial estritamente maior que tw
  para alma, ou tf para mesa. Sugestão editável, sem crédito resistente.
- Largura automática até a extremidade da placa.
- Um campo de trecho reto por família. O mesmo valor vale para o patamar
  horizontal superior e para o patamar vertical da ponta. Usual: 20 mm.
- Chumbadores: o usuário quer alternativas externas e entre as mesas.
  Arranjos internos/mistos ainda exigem método de distribuição demonstrado.

## Implementação local

Pasta `base_plate_overlay/lro`, ainda ausente do builder/allowlist de produção.

- 4/6/8 chumbadores externos, campo inteiro `external_anchor_count`.
- B=(nb/2−1)a2+2a1; posições compartilhadas por equilíbrio, cone, desenho,
  arruelas, interferências e relatórios. Resíduos de N/M usam nb/2 por linha.
- Seis nervuras reais, planta/cortes e perfis cotados, larguras automáticas,
  patamares comuns nas duas pontas. Entradas inativas preservadas.
- Interface oferece espessura comercial sugerida sem sobrescrever valor
  editado ao alterar o perfil. Importações legadas mantêm sua geometria.
- Interferências calculadas com contornos reais de nervura, haste, furo e
  arruela. Seis chumbadores externos têm barra central em cada linha: há
  colisão verdadeira com a nervura central correspondente.
- Avisos geométricos novos preservam os cálculos independentes e a
  exportação. O aplicativo NÃO declara calculada a resistência das nervuras.
- Assinaturas dos registros vinculadas às dimensões ativas das nervuras.
- Word resumido: exatamente duas tabelas, dados/propriedades e verificações.
  Completo: geometria, equações e componentes. Quantidades e soma das barras
  adaptadas; removidas quebras manuais que causavam páginas vazias.
- Flexão bruta da placa da chave sob cortante puro recebe todas as barras.
- Adaptadores ACI adicionais e estados complementares da chave continuam
  limitados a quatro barras quando aplicável, com pendência específica;
  não se descarta o cálculo NBR nem o cone independente.

## Validação concluída nesta etapa

`python -m pytest -q tests/test_base_external_rows.py`: 65 testes passaram.
Cobrem equilíbrio dos 12 exemplos em 4/6/8, reversão de M, tração analítica,
cone e cortante com todas as barras, geometria das seis nervuras, colisão
central verdadeira, assinaturas, importação, SVG e Word com duas tabelas.

Comparação anterior dos 12 casos de quatro barras preservou resultados
numéricos, geometria e IDs das verificações; identidade do resultado da
placa da chave mudou pela extensão serializada, sem alterar resistências.
AppTest sem exceções; alternar nenhuma/ambas preserva espessura editada.
Croqui das seis nervuras e Word resumido conferidos visualmente.
Documento completo compactado de 13 para 9 páginas no caso didático;
páginas vazias removidas e as nove páginas conferidas visualmente.

## Fontes e limites técnicos

NBR fornecida: `06-NBR-8800-24-25.pdf`, páginas PDF 122–131, impressas
100–109, seção 6.7. Fonte normativa, não o OCR auxiliar.
- 6.7.1.1 admite outros métodos/configurações mediante 6.1.1.3.
- 6.7.2.1: Tipo 1 com quatro a oito chumbadores; Tipo 2 com quatro.
- Tipo 1: L=d+4a1; B=(nb/2−1)a2+2a1.
- O modelo não qualifica automaticamente outros arranjos ou bases enrijecidas.

AISC DG1, terceira edição (2024), seções 3.2.1 e 4.3.2, apêndice D:
https://welovesteelconstruction.ssi-steel.com/wp-content/uploads/2024/10/Design_Guide_01__Base_Plate_and_Anchor_Rod_Design_3rd-Edition.pdf

Bases enrijecidas exigem caminho de esforços estabelecido ou análise de
linhas de plastificação; distribuição depende também da placa e das nervuras.
Exemplo 4.7-7, de oito barras, é base com contraventamento/gusset, sem
qualificação automática do detalhe atual. Errata AISC de 23/05/2025 conferida.

SCI P207, seção 6.8: verificar esforços atraídos pelas nervuras, soldas,
pressão e transferência; não define automaticamente a partilha do arranjo
completo de seis nervuras. SCI P398, seção 5.5: componentes de bases.

O candidato histórico `stiffened_base_kernels_candidate_20261017` compõe
quatro chumbadores externos e duas nervuras alinhadas à alma. Usa faixas
simétricas, modelos P207/P398/Bellei/DG1 e qualificações específicas. Não
pode ser ativado silenciosamente para quatro nervuras laterais ou chumbadores
internos. Ainda não foi incorporado ao módulo de produção desta revisão.

## Pontos realmente pendentes

1. Modelo demonstrado de distribuição/resistência do conjunto enrijecido,
   inclusive nervuras, soldas, placa e receptores. Não inventar rateio igual.
2. Modelo para chumbadores internos/mistos sob N/M, sem estender fórmulas
   Tipo 1 ou Tipo 2 além de seu domínio.
3. Concluir interface/MC do modelo resistente escolhido; empacotar, testar
   integração e só então publicar/conferir no Streamlit.

O usuário respondeu à pergunta de referência enviando o AISC DG1, 3ª edição.
Leitura e aplicação registradas em `BASE_FIXED_DG1_ASSESSMENT.md`. O guia
indica análise elástica com caminho estabelecido ou linhas de plastificação
para bases enrijecidas e orienta o modelo local por MEF no Apêndice D; não
contém um dimensionamento fechado do arranjo completo de seis nervuras.
Não repetir a pergunta sobre possuir uma referência. Não há dúvida geométrica
pendente. Falta definir o método local e validá-lo antes de dar crédito resistente.

## Retomada de 27/11/2026 após o reboot

Fontes recuperadas de `codex/base-fixed-review-20261127` (a7d1ef5) para o
ramo atual `codex/w-splice-biaxial-r01`. O nome deste último é histórico;
a emenda entregue tem escopo N/M forte/V.

Interface isolada em `preview_base_fixed.py`:
- Colunas de mesma largura: entradas à esquerda, desenho à direita.
- Desenho acompanha a rolagem no desktop; no celular segue o fluxo normal.
- Vistas ampliadas de planta/corte; conjunto, nervuras e ancoragem separados.
- Texto de equilíbrio usa a quantidade real de barras por linha: 2, 3 ou 4.
- Medidas editadas sobrevivem à desativação/reativação das nervuras.
- Alterar entradas invalida o Word anterior. Resumido mantém duas tabelas.

`base_local_geometry.py` prepara posições externas/internas/mistas, materiais
elásticos explícitos, dados de malha e transporte estático das ações entre o
topo numérico e a placa. Rejeita dados inválidos, colisões e JSON incompleto.
Não expõe propriedades derivadas/resistentes do Tipo 1 para o modelo local.
**Não gera malha, não resolve a base e não verifica suas resistências.**

Validação desta retomada:
- 96 testes de geometria, equilíbrio analítico, JSON, Word e interface passaram.
- Desktop: painel sticky; celular: 390 px, sem transbordamento horizontal;
  nenhuma exceção na interface.
- CalculiX 2.24 executado nos exemplos oficiais `beam10p` (C3D10) e
  `testmortar` (contato normal). Resultados conferem com referências do autor.
  Procedimento em `tools/validate_base_solver.py`.
  **Essa comparação não valida a base proposta.**

## Pendências atuais

A inclusão do motor local já foi autorizada. Não repetir essa pergunta.
Implementação em `tools/base_cfe`: malha sólida com os componentes reais,
tetraedros quadráticos, interfaces soldadas conformes, contato unilateral,
chumbadores individualizados e cargas distribuídas em equilíbrio com N/M/V.
O caso sintético compacto é reproduzível por `python -m tools.base_cfe.smoke`.
Não é exemplo de dimensionamento nem entrada padrão do aplicativo.

Validação de software desta etapa: 7 testes novos de forças nodais,
transporte dos momentos, simetria e rejeição de saídas antigas; junto com
os 14 do benchmark, 21 passaram. Os exemplos oficiais `beam10p` e
`testmortar` também reproduziram suas referências no executável recuperado.
Malhas próprias foram geradas, com otimização dos elementos curvos e
jacobianos positivos. A primeira malha completa teve 277621 nós; a versão
com simetria e malha ajustada teve aproximadamente 109461 nós. O caso
compacto tem aproximadamente 59251 nós.

Histórico das primeiras tentativas, antes dos diagnósticos abaixo: a tentativa maior
com mortar foi encerrada pelo processo (retorno -9, sem saída final). A
alternativa por penalidade com solver iterativo não convergiu; com solver
direto chegou a iterar, mas ultrapassou o limite de execução antes de
concluir. Não interpretar progresso de iterações como solução válida.
As opções e limites estão no README do adaptador. A formulação para o app
usa materiais elásticos e pequenos deslocamentos com contato unilateral;
não adicionar P-delta global pelo trecho numérico de coluna.

Faltam concluir a solução/recuperação dos esforços, conferir referências e
refinamento e integrar à MC. Nenhuma resistência nova está liberada.

DG1 D.6 recomenda comparação com ensaios. `benchmark-data.zip` e a tese
completa de Gomez já foram recebidos. A pesquisa de Hassan (2022), UC Davis,
é fonte complementar; não substitui automaticamente os dados brutos.

O usuário reforçou em 28/11/2026: não entrar em ciclo de acrescentar
verificações. O escopo permanece placa, chumbadores, nervuras, soldas e
pressão de apoio. Análise global permanece no Robot; os aplicativos de
rigidez recebidos não ampliam esse escopo.

ZIPs e carregador do Streamlit **não alterados nesta etapa**. Estes arquivos
são revisão em andamento. Não declarar a base completa nem iniciar outra
família antes de concluir seu modelo local.
