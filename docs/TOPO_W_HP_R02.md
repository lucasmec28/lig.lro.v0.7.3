# Topo de pilar W/HP com viga soldada · R02

O cartão continua em estudo. O método é analítico e cobre o nó local entre almas coplanares, com carregamento de um só lado da viga. Os testes conferem componentes e a implementação. Não há ensaio de validação do conjunto inclinado com a mesma geometria.

## Uso

1. Escolha os perfis e a inclinação. A viga é representada como contínua, com espaço para executar os cordões. As duas seções de aplicação de força são internas por padrão. Se houver uma ponta próxima, o controle avançado distingue as faixas de redução para cada mesa do pilar, sem pedir o comprimento do balanço. Confira as faixas ao mudar o perfil ou a inclinação.
2. Os comandos **Importar JSON** e **Baixar JSON** ficam no topo. O JSON v2 guarda as entradas e recalcula as resistências ao abrir. Arquivos v1 compatíveis preservam as reduções locais obtidas da antiga geometria, a contenção declarada e as combinações. Sem confirmação de travamento, o comprimento destravado começa em aberto.
3. Selecione a opção com quatro chapas apenas para pares de altura total, um por mesa do pilar, com soldas nas duas faces à alma e a ambas as mesas da viga. Verifique tolerâncias, alinhamento e acesso. Compare os limites geométricos e as sugestões antes de detalhar.
4. Use os esforços simultâneos de cálculo do pilar sobre a face inferior da viga. N positivo comprime, V positivo aponta para a direita e M positivo é anti-horário. Transporte os momentos se a seção de saída do modelo de barras for diferente. O caso de força mínima de 6.1.5.2 mantém M e a direção da força, além de se conservar a combinação original.
5. Informe o maior módulo axial Nv junto ao painel e a força cortante Vv do trecho à direita sobre o nó, positiva na normal local ascendente. Confira os sinais no modelo global. Soma-se Vv à força da mesa direita, inclusive no teste de força mínima. Vv = 0 supõe corte nulo. Nv = 0 mantém a convenção de trecho direito livre de axial e adota o módulo da transferência tangencial. Campo vazio deixa o painel pendente.
6. A tabela principal contém somente controles da configuração escolhida, cada um com seu caso determinante. Cada par de chapas e seus filetes recebem a força integral da respectiva mesa. O escoamento, o enrugamento da alma e a flexão da mesa da viga sem as chapas aparecem separadamente para comparação. Quando as chapas são desligadas, esses controles voltam à tabela principal. O painel e a estabilidade lateral continuam sujeitos à verificação nos dois arranjos.
7. Os índices usam valores sem arredondamento intermediário. O Word resumido apresenta uma tabela de dados e outra de resultados, além do desenho e das ressalvas. O detalhado acrescenta premissas, fórmulas e contas por caso. Uma pendência impede concluir a verificação, mesmo com máximos parciais abaixo de 100%.

## Flambagem lateral da alma

Aplica-se a ABNT NBR 8800:2024 com Errata 1 de 2025, itens 5.7.5 e 5.7.9. Verifique no projeto qual contenção existe no nó. O apoio da viga sobre o pilar e o modelo plano, isoladamente, não comprovam a contenção lateral relativa das mesas.

- Com essa contenção confirmada, a verificação de 5.7.5.1 é dispensada. Sem ela, use o maior comprimento destravado das duas mesas que contém o nó.
- Para ρ = (h/tw)/(ℓ/bf), os limites são 1,70 com rotação livre e 2,30 com rotação impedida. Dispensa geométrica somente acima do limite aplicável. Com rotação incerta, avaliam-se ambos os ramos aplicáveis. Cr = 16E por padrão e 32E apenas quando o momento da **viga** na região de aplicação permanece abaixo de Mr em todas as combinações.
- Como hipótese conservadora, considera-se comprimida a mesa carregada e somam-se as parcelas positivas das duas linhas no mesmo trecho. Essa extensão inclui o caso de binário. O dimensionamento global das barras, a rigidez do nó e o sistema de contenção de 4.12 continuam no projeto estrutural.
- Se a resistência com rotação livre for insuficiente, são necessárias contenções das duas mesas. Com rotação impedida, a alternativa à contenção da mesa tracionada é o par conforme 5.7.9.3 e 5.7.9.4. Usam-se 0,75h e uma faixa de 25tw em posição interna ou 12tw junto à ponta, limitada ao passo dos pares. Mantêm-se os controles da seção líquida, das soldas, da esbeltez e das dimensões mínimas.

## Comparações por componente

| Referência | Grandeza | Reprodução e decisão |
|---|---|---|
| CBCA, Ligações em estruturas metálicas (2017), §5.12, pp. 105–106 | Garganta nos pontos A e B | Manual 174 e 108 MPa. Cálculo com garganta de 3,5 mm dá 173,88 e 108,57 MPa. Com perna de 5 mm e garganta exata, 172,13 e 107,48 MPa. A seção ligada projetada entra na envoltória com o binário e o grupo elástico. A extensão a inclinação e axial é própria. |
| AISC DG13, exemplo 6-1 | Força por mesa e resistências locais, em kip | Para 172 kip publicados, obtêm-se 172,216. Flexão da mesa, escoamento, enrugamento e painel publicados em 123, 144, 138 e 139 kip. Reprodução pelas equações do guia em 122,513, 143,514, 137,654 e 139,061 kip. |
| AISC DG39, exemplo 5.2-1 e p. 148 | Decomposição do momento e do axial, esforço complementar | 47,96 kip para 48,0 kip publicados. Na comparação de reforços, 100 kip em tração e 69 kip em compressão por diferença. O aplicativo dimensiona os pares para a força integral. |
| AISC Design Examples J.7, W24×55 | Flambagem lateral da alma | 141,955 kip ante 142 kip publicados, com os dados arredondados do exemplo americano. Os coeficientes brasileiros são aplicados separadamente. |
| Bentley, RAM Connection, Panel zone web shear | Painel sem crédito de deformação plástica | Para W 200 × 15 com fy = 345 MPa, as expressões LRFD dão 160,22 kN contra 161,84 kN no modelo brasileiro. A 60% da força de escoamento, 128,17 e 129,47 kN. O app inclui o corte adjacente com sinal, conforme 5.7.7. |
| UC San Diego, SSRP 16-10, 2017 | Interação na chapa e resultante nos filetes | Adaptam-se as equações 1.10, 1.15, 1.17 e 1.21 para a força integral, sem ganho direcional. O índice da interação é o inverso do multiplicador que leva à unidade. A hipótese de resultante média em cada trecho reto não resolve picos nas terminações. |

Os exemplos americano e brasileiro têm critérios de segurança próprios. As comparações usam equações publicadas, sem execução comercial do RAM. Os ensaios da UCSD correspondem a outra configuração. O estudo cobre carregamento estático no plano, sem força localizada oposta na mesa superior. Fadiga, torção, efeitos fora do plano, deformabilidade e qualificação de soldagem ficam fora da rotina.

## Reprodução

Execute `python -m pytest -q tests/test_joelho*.py tests/test_catalogue_borders.py test_catalogue_home.py`. A matriz de referência de `tests/test_joelho_r02.py` usa W 200 × 15, inclinação de 10%, duas seções internas, ℓ de 3 m, rotação livre e Cr = 16E. São seis conjuntos de esforços fictícios em dois arranjos. Os valores de referência foram obtidos em cálculo separado com equilíbrio matricial, quadratura de Gauss das oito linhas de solda e solução da interação por busca da raiz positiva. A verificação complementar de 298 grandezas apresentou desvio absoluto máximo inferior a 10⁻⁹ nas unidades de cada grandeza. Para flambagem lateral, somaram-se os índices independentes das duas forças de compressão.

Consulte [CBCA](https://www.jodi.com.br/wp-content/uploads/2021/01/Manual-CBCA-LIgacoes-em-estruturas-metalicas.pdf#page=106), [AISC Design Guides](https://www.aisc.org/aisc/publications/design-guides/design-guides-for-download/), [J.7 com resolução](https://www.shitaoshi.web.illinois.edu/resources/aisc-de/J.07-concentrated-forces-beam-bearing-on-girder.html), [documentação do RAM](https://docs.bentley.com/LiveContent/web/RAM%20Connection%20Connection%20Design-v2026/Help/en/Topic/rc/Topic/Help/c-rc%20Panel%20zone%20web%20shear.html) e [relatório da UCSD](https://www.aisc.org/media/hsrndeef/experimental-verification-of-a-procedure-for-smf-continuity-plate-weld-design-mashayekh-and-uang.pdf).
