# Contraventamento W com gusset — WWG-R02

Revisão de 27/11/2026. Prioridade confirmada pelo usuário: concluir este ajuste
antes do motor elástico local da base W engastada, cuja implementação foi
autorizada. Depois da base engastada, permanecem base rotulada e duas talas
para alma de coluna/viga, uma família por vez.

## Desenho da geometria atual

As vistas usam o mesmo `geometry(Case)` do cálculo. Representam os perfis
selecionados, a inclinação, o contorno do gusset, cada furo do grupo e o retorno
das mesas. A vista rebatida da alma cota passos, distâncias de extremidade,
quantidade de posições/linhas e comprimento total do recorte. As seções
completa e recortada mantêm d e mostram bf, tw e tf.

Mantidos os detalhes confirmados: 10 mm na horizontal junto à coluna; 10 mm
no eixo até o retorno das mesas; 20 mm perpendicularmente à borda inferior;
35° entre borda superior e diagonal. Vista de mesa com ligação unilateral e
hachura das projeções removidas. Raiz com dois filetes e perna informada.
A coluna tem profundidade e espessuras reais; seu comprimento é representativo.

O desenho se atualiza ao alterar as entradas, antes do cálculo. Download em
SVG com texto vetorial; a versão completa do Word inclui o desenho atual.
A miniatura do catálogo permanece um exemplo explicitamente identificado.

## Le com entrada direta ou K × L

`Le` é o comprimento efetivo de flexão, distinto de uma cota geométrica. O
formulário explica L, K e a escolha do maior Le entre as direções consideradas.
O comprimento global da diagonal continua no modelo do Robot.

Dois modos explícitos, sem alterar resistências quando o Le final é o mesmo:

- Informar diretamente os dois Le, preservando o preenchimento anterior.
- Informar L e K para cada trecho, ou selecionar uma cota geométrica como L.
  A medida selecionada acompanha a geometria, e Le = K × L é recalculado.

Cotas disponíveis: D total (ponta até mesas completas), D livre (última posição
de parafusos até mesas completas) e G eixo (mesa da coluna até primeira posição
de parafusos, na direção da diagonal). Um croqui separado identifica os trechos
e os comprimentos nas bordas da faixa nominal do gusset. São medidas, não
condições de apoio; sua escolha exige compatibilidade com o método do projeto.

Nenhum K é presumido. O detalhe unilateral, ligado somente à mesa da coluna,
não foi equiparado automaticamente a um gusset de canto ligado à viga e à
coluna. A referência dos vínculos/método continua explícita. Dados ausentes
mantêm a estabilidade correspondente pendente, preservando resultados
independentes e exportação. A condição local da coluna é um campo separado.

Mantidos os critérios resistentes, fontes, domínio e limites descritos em
`W_GUSSET_R01.md`. Esta revisão não é uma nova qualificação do modelo de faixa
equivalente nem uma aprovação global da estrutura.

## Memória e persistência

Resumo com exatamente duas tabelas nativas editáveis: entradas/propriedades
e resultados governantes. Registra modo, L, K, Le usado, cota selecionada e
referência; a versão completa inclui também o croqui de estabilidade quando
há compressão. A paginação depende das entradas e das pendências.

Alterações invalidam os resultados anteriores e os downloads de Word até
recalcular. O SVG sempre representa a geometria atual. Valores dos controles
condicionais e modos de estabilidade são preservados ao retornar do catálogo
e ao alternar o modo de entrada.

## Verificação

```sh
python -m pytest tests/test_w_gusset_engine.py -q
python -m pytest tests/test_w_gusset_ui.py -q
python -m pytest test_catalogue_home.py -q
```

Testes numéricos independentes das cotas, equivalência direta/K × L,
alteração da geometria, K ausente, duas tabelas Word, furação/cotas SVG,
recalcular após editar e preservação do preenchimento na navegação.
Word completo e resumido renderizados e inspecionados em todas as páginas;
geometria conferida no exemplo, no par W200 indicado pelo usuário e com outro
ângulo/grupo de parafusos. Nenhum resultado de exemplo é atribuído ao projeto.

Publicação limitada aos quatro módulos W-gusset, sua miniatura, manifesto e
preservação de suas entradas no despachante do aplicativo.
As demais famílias do pacote de produção permanecem byte a byte iguais.
O trabalho da base engastada permanece no ramo dedicado, sem inclusão nesta
entrega.
