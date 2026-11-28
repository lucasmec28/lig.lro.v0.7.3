# Base W — ensaios recebidos e integração para validação

28/11/2026. Esta etapa integra os dados experimentais; não é uma simulação
da base, nem qualificação das nervuras ou dos chumbadores internos.

## Fonte recebida

Arquivo do usuário: `benchmark-data.zip`, 968346 bytes.
SHA-256: `bb1b237fe13de80f8d226cd786b580cb928befed685373f68a653810cf021ad6`.
Sete pastas `Test 1` a `Test 7`, cada uma com `Data_TestN.xlsx` e
`Metadata_TestN.docx`. A pasta raiz `/` do ZIP é ignorada; nenhuma entrada
é extraída pelo importador. Os originais não são alterados nem redistribuídos
no repositório.

Os sete textos de metadados foram lidos. As duas páginas do Word do ensaio 1
foram renderizadas e conferidas, inclusive a figura originalmente em EMF.
As figuras de planta dos ensaios com quatro e oito barras foram conferidas.
A figura do aparato é comum aos sete documentos.

## Dados explicitamente disponíveis

Todos os ensaios usam coluna W8×48, altura de carga 92,5 in / 2349,5 mm,
chapa quadrada de 355,6 mm e graute de 2 in / 50,8 mm. O diâmetro informado
é 0,75 in no trecho liso e 0,65 in no trecho roscado. O documento informa
que a rosca se estende até 2 in abaixo do topo do concreto; isso NÃO é o
embutimento total nem o comprimento deformável completo da haste.

| Ensaio | Chapa (mm) | Barras | Axial informado (kN) | Carregamento lateral |
|---|---:|---:|---:|---|
| 1 | 25,4 | 4 | 0 | Monotônico |
| 2 | 25,4 | 4 | 0 | Cíclico, envelope fornecido |
| 3 | 25,4 | 8 | 0 | Cíclico, envelope fornecido |
| 4 | 38,1 | 4 | 411 | Cíclico, envelope fornecido |
| 5 | 25,4 | 4 | 411 | Cíclico, envelope fornecido |
| 6 | 50,8 | 4 | 411 | Cíclico, envelope fornecido |
| 7 | 25,4 | 4 | 677 | Cíclico, envelope fornecido |

Os valores da tabela são transcritos. Em 28/11/2026 o usuário determinou usar
as conversões corretas no aplicativo, preservando o método da referência.
Na comparação experimental, usam-se as colunas originais em kip/in/ksi e
conversão precisa para N/mm/MPa; não se reutilizam os fatores arredondados
das colunas SI. Os arquivos recebidos permanecem intactos.

As forças de chumbador foram inferidas pelos autores a partir de deformações
medidas e de ensaios auxiliares de tensão-deformação. As curvas representam
força POR BARRA no lado tracionado, não a soma da linha. O ensaio 3 separa
barras internas e externas.

O título dos gráficos `xl/charts/chart2.xml`, vinculado à coluna Data!C,
declara Column Drift como deslocamento lateral/altura, em porcentagem.
Portanto, deslocamento no ponto de carga = drift/100 × altura de carga.
Isso não é a rotação isolada da base: inclui a deformação da coluna.

## Divergências mantidas visíveis — conversões decididas pelo usuário

1. Todas as colunas Data!E de momento usam `=Dlinha*0.11`.
   Pela definição de libra, polegada e gravidade padrão,
   1 kip·in = 0,1129848290276167 kN·m. A coluna SI fica aproximadamente
   2,641794% abaixo da conversão precisa. No ensaio 3, as abscissas das
   forças (I e N) usam 0,1129; também não são idênticas à coluna E.
2. O concreto do ensaio 4 é descrito como 4,42 ksi = 29,2 MPa.
   A conversão de 4,42 ksi resulta em aproximadamente 30,474827 MPa.
   Não se escolheu silenciosamente entre essas duas resistências.
3. O desenho indica borda de 1,5 in (38,1 mm), enquanto o texto arredonda
   para 38 mm. Registrar a fonte/unidade adotada também na geometria.

A seleção de curvas para este projeto deve informar
`basis='original_imperial'`. A função genérica de auditoria não transforma
uma decisão deste projeto em regra universal para outros arquivos. A seleção
registra as células realmente utilizadas. Não pedir novamente aprovação das
conversões. Conflitos de material entre documentos não são erros de conversão;
os ensaios afetados não serão usados para qualificar o modelo sem resolver a
fonte, mas isso não impede trabalhar nos demais casos ou no método.

## Mapeamento das curvas

| Dados | Momento original / SI | Resposta original / SI |
|---|---|---|
| Drift, ensaios 1–7 | D / E | C, unidade no gráfico |
| Força por barra, ensaios 1, 2, 4–7 | D / E | F / G |
| Força por barra interna, ensaio 3 | G / I | H / J |
| Força por barra externa, ensaio 3 | L / N | M / O |

No ensaio 3, por exemplo, a linha 7 contém momentos de -0,008174349,
248,72762 e 254,26459 kip·in nas três séries. Nunca alinhar essas respostas
por número de linha. São quinze curvas independentes no conjunto.

Algumas histórias de força terminam antes da curva de drift. Ausências
permanecem ausências; não recebem força zero. Há também trechos descendentes
após o pico. A seleção para comparação elástica deve identificar linhas e
fundamento; não se reordenam os pontos para produzir uma curva crescente.

## Ferramentas e verificações implementadas

`tools/base_benchmark.py` lê o ZIP diretamente, identifica cada arquivo por
SHA-256 e preserva valor, fórmula, célula e linha. O acesso à folha é pelo
nome Data, pois alguns arquivos abrem em uma folha de gráfico.

A comparação recebe resultados efetivamente calculados por outro módulo,
interpola apenas esses resultados nos momentos experimentais e relata erros
absolutos/relativos. Não extrapola nem transforma concordância em aprovação
estrutural. Não há tolerância de aceitação adotada automaticamente.

Execução da auditoria (openpyxl necessário no ambiente de desenvolvimento):

```bash
python tools/base_benchmark.py /caminho/benchmark-data.zip --project-units --output /caminho/audit.json
LRO_BASE_BENCHMARK_ZIP=/caminho/benchmark-data.zip python -m pytest -q tests/test_base_benchmark.py
```

Resultado em 28/11/2026: 14 testes passaram, incluindo os quatro testes que
leem o ZIP recebido. Os testes sintéticos verificam unidades, preservação
de pontos, interpolação e tratamento de ausências. Não são resultados de
uma base simulada. O conjunto experimental não é incluído no pacote do app.

## Complemento recebido em 28/11/2026

O usuário forneceu a tese completa *Behavior and Design of Column Base
Connections*, Ivan Ricardo Gomez (2010), 590 páginas. SHA-256:
`876b76f00ca152fc5f85182419b0780fa58e6c81a749d7b72bf72ebc332b7a96`.
Não solicitar novamente. A página física PDF corresponde à impressa +27.

As figuras 5.3 e 5.5 foram conferidas visualmente no PDF recebido. A figura
5.3 (PDF 333 / impressa 306) mostra pedestal escalonado: trecho superior
de 2 ft de largura, projeções inferiores de 1 ft para cada lado, altura
total 2 ft, com degrau de 6 in. Não substituir esse aparato por um bloco
retangular e alegar reprodução exata do ensaio. A figura 5.5 (PDF 335 /
impressa 308) mostra porca e arruela superior, não fornece novas cotas.

Seção 5.4, página impressa 253 (PDF 280): o modelo da pesquisa adota
E do aço = 29000 ksi, concreto = 3500 ksi e graute = 3000 ksi; Poisson
0,3 para aço e 0,2 para concreto/graute. São hipóteses elásticas do modelo
publicado, não propriedades medidas dos materiais do projeto. Não calibrar
esses parâmetros silenciosamente às curvas. O DG1 D.5 fornece também a
opção de E calculado pela resistência; a opção usada deve ficar identificada.

O relatório original de Gomez, Deierlein e Kanvinde (2010), *Exposed Column
Base Connections Subjected to Axial Compression and Flexure*, é citado pelo
DG1. A busca na página do autor, AISC e arquivos disponíveis não localizou
o PDF desse relatório nesta etapa. Não confundir com os sete
ensaios de transferência de cortante publicados em 2011.

### Complemento localizado na tese de Gomez (2010)

Cópia textual pública de *Behavior and Design of Column Base Connections*,
seção 5.2.1, páginas impressas 206–210:
https://www.scribd.com/document/951368394/Gomez-IR-Kanvinde-AM-John-E-Bolander-Kenneth-J-Loh-Behavior-and-Design-of-Column-Base-Connections-UMI-3427370-2010

Dados recuperados: embutimento 22 in; arruela enterrada e de nivelamento
2,75 × 2,75 × 9/32 in; superior 2 × 2 × 7/32 in; furos das arruelas
superior/de nivelamento 7/8 in. Graute rente à placa. Aperto manual + 1/8
de volta, sem protensão especificada; porcas inferiores em contato.

Tabela 5.6: concreto M4 = 4247 psi; M7 = 4394 psi. Divergem de 4,42 e
4,93 ksi do ZIP. Ambos continuam sem validação numérica.

Conferência visual concluída no PDF recebido. Não medir cotas pela escala
aparente. A montagem experimental com porcas/arruelas de nivelamento deve
ser preservada ao reproduzir o ensaio, sem confundir com a montagem genérica
do Apêndice D do DG1.

## Programas auxiliares recebidos

Cinco ZIPs contêm aplicativos Windows para rigidez rotacional de bases
expostas, embutidas e em cálice, e interação de ligação embutida. Foram
inspecionados estaticamente, sem executar os binários. O aplicativo de base
exposta calcula rigidez secante; não é o motor de distribuição por CFE das
seis nervuras. Seu aviso de substituição do momento pelo momento-limite não
será reproduzido silenciosamente. Não incluir verificações de rigidez global,
cálice, armaduras ou outras tipologias apenas porque vieram nesses ZIPs.

Fontes complementares efetivamente lidas:

- Hassan (2022), dissertação UC Davis, capítulo 3, páginas PDF 60–65:
  https://escholarship.org/uc/item/3fz0b8mh . A numeração de seis casos e
  alguns materiais/axiais diferem do benchmark. Não substituem os metadados.
- Khani et al. (2025), seções 2.1–2.4, páginas 4–8:
  https://doi.org/10.3390/buildings15132255 . A pesquisa define hipóteses
  próprias para modelos paramétricos; suas proporções de fundação, atrito
  e protensão não foram atribuídas aos ensaios recebidos.

## Estado da ligação

O importador e a comparação estão disponíveis no ramo de revisão. O motor
CFE ainda não foi implementado/qualificado como ligação completa, e a base
com nervuras ou chumbadores internos ainda não foi liberada no Streamlit.
Não se iniciou a próxima família. A ordem permanece em
`BASE_FIXED_REVIEW_IN_PROGRESS.md`.
