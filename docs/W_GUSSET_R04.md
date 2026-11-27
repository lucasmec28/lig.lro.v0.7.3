# W–gusset–coluna W — WWG-R04

## Critério adotado pelo usuário em 27/11/2026

Após esclarecer a ausência de travamento externo no retorno das mesas,
o responsável técnico confirmou: “K=2 mesmo”. Foi aceita a hipótese local
de recorte em balanço, com raiz idealizada como fixada no trecho W completo
e sem crédito da contenção lateral/rotacional pelo grupo de parafusos.

No padrão automático:

`L = brace_end + (rows − 1) × pitch + gusset_end + 10 mm`

`K = 2,0; Le = 2 × L`

Na geometria enviada pelo usuário, 40 + 2 × 70 + 40 + 10 = 230 mm,
portanto Le = 460 mm. A diagonal W 200 x 52,0 (H) está ligada a coluna
W 460 x 60,0, com inclinação 54°. O comprimento global informado de
6930 mm não é aplicado à seção recortada local.

Esse K é uma hipótese de projeto declarada, não uma prescrição específica
da NBR 8800 ou demonstração de limite conservador universal. O usuário
solicitou investigar o fator mais profundamente somente após terminar
as ligações da fila. Ver `FILA_LIGACOES.md`.

## Implementação

O modo automático é o padrão de novos casos. L, K e Le ficam visíveis,
sem entradas duplicadas. O cálculo de L acompanha o desenho e o arranjo.
Modos manuais ficam no ajuste avançado. Os projetos JSON antigos conservam
seus métodos e valores; selecionar Automático aplica o padrão novo.
Os campos manuais ocultos permanecem preservados no JSON e ao trocar modos.

O K do recorte e o K do gusset são independentes. O gusset continua com
K = 1,20 e L no eixo entre a coluna e a primeira posição de parafusos.
O critério automático do recorte é registrado no resultado, no croqui e
nas duas memórias Word. O resumo continua com exatamente duas tabelas.
Não se exige referência manual para executar os dois modos automáticos.
A contenção local da coluna continua uma declaração independente.

Equações resistentes e demais famílias de ligação não foram alteradas.

## Verificação

Testes cobrem o caso 230/460 mm, atualização após mudar o número de
parafusos, independência dos fatores, equivalência com o mesmo Le manual,
manutenção dos JSONs anteriores, rascunhos, mudança de modo e navegação,
presença do critério nas memórias completa/resumida e integridade do pacote.
Resultado local: 48 testes de cálculo/JSON/Word e 5 testes de interface
aprovados. Extração validada pelo carregador real; somente os quatro módulos
W–gusset foram alterados dentro do pacote. O exemplo com alma fina apresenta
não atendimento da estabilidade local com K = 2; o resultado é mantido e
não impede os relatórios.

## Referências da discussão do modelo

- Dowswell (2016), Stability of Rectangular Connection Elements, Figura 3:
  modelo de recorte em balanço e discussão de condições de contorno.
  https://ej.aisc.org/index.php/engj/article/view/1106
- Errata (2018), exemplos 1–2: vigas travadas por laje junto ao recorte,
  com K = 0,5. Esse K não foi transferido à diagonal sem trava.
  https://ej.aisc.org/index.php/engj/article/download/1130/1129/1129

Essas referências fundamentam a discussão; a adoção de K = 2,0 nesta
tipologia foi explicitamente definida pelo responsável técnico.
