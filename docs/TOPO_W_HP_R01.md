# Topo de pilar W/HP · viga soldada · R01

A rotina verifica o encontro de um pilar vertical com a face inferior de uma viga inclinada ou horizontal. Os perfis laminados W ou HP têm almas coplanares. O cartão laranja indica um modelo em estudo. O exemplo usa ações fictícias para demonstrar a interface.

## Como representar o nó

1. Escolha os dois perfis. A viga é contínua à esquerda. Meça B até a ponta direita na face inferior, a partir da interseção dessa face com o eixo do pilar. A inclinação positiva sobe para a direita. Para representar uma ligação espelhada, reflita o desenho e os sinais de i, V e M.
2. Use os pares de enrijecedores para instalar quatro chapas de altura total, duas por seção de aplicação de força. Cada chapa faz 90° com a mesa da viga. A face exterior acompanha a face externa da mesa do pilar. As dimensões sugeridas consideram o espaço livre e um recorte com folga nominal de 2 mm sobre o raio. Confira as tolerâncias. Ao desmarcar a opção, todas as contribuições e verificações dessas chapas são retiradas.
3. Digite as ações simultâneas do pilar sobre a viga no ponto de medição de B. N positivo é compressão, V positivo atua para a direita e M positivo gira no sentido anti-horário. Use kN e kN·m. Se o resultado do modelo global estiver no eixo da viga, transporte o momento até a face de ligação antes de preencher.
4. Informe as ações adicionais quando houver esforço no balanço. Vv é o corte simultâneo do trecho direito sobre a seção, positivo na normal local ascendente. Nv é o maior módulo axial da viga junto ao painel. A opção sem ações no balanço usa Vv nulo e Nv igual ao módulo da componente tangencial.
5. O aplicativo resolve cada combinação ao confirmar a edição. Para resultante de força não nula abaixo de 45 kN, a envoltória inclui as ações informadas e a verificação de resistência mínima de 6.1.5.2. Cada critério é maximizado separadamente. A coluna de identificação conserva a primeira combinação em caso de empate.

O arquivo JSON guarda as entradas e as combinações. Na abertura, as propriedades são obtidas do catálogo do próprio aplicativo, e o cálculo é refeito. O desenho cotado pode ser salvo em PNG. A memória resumida reúne duas tabelas e a prancha. A memória detalhada acrescenta as hipóteses, as expressões, as substituições e os resultados de todas as verificações.

## Hipóteses da verificação

- Com α = arctan(i/100), as ações locais são P = N cos α − V sen α e T = V cos α + N sen α. O braço do binário na face é z = (dₚ − tfₚ)/cos α. As mesas transmitem P/2 ± 1000 M/z e a alma transmite T. O modelo transfere as ações integralmente pelos filetes.
- Para o grupo de soldas, compara-se o modelo de binário com uma distribuição normal elástica que utiliza as áreas e a inércia das linhas de garganta. A tensão uniforme de cisalhamento na alma é combinada vetorialmente com a normal nesse trecho. As soldas das mesas usam a menor garganta dos dois diedros. Desprezam-se retornos e curvas. Conferir a preparação da junta, a posição de cada borda e o procedimento de soldagem.
- A viga sem reforço é verificada para flexão local da mesa tracionada, escoamento local e enrugamento da alma, conforme o sinal e a distância de cada mesa à extremidade. Com reforço, esses índices passam a ser comparativos. A menor resistência aplicável estabelece o excedente local. Como escolha conservadora, a rotina verifica cada par de chapas e cada caminho de soldas pela força integral daquela mesa. Os filetes de cada par são duplos nas duas mesas e na alma.
- O painel é avaliado por analogia com uma ligação de almas coplanares. Considera-se Vv + Fdireita, inclusive o sinal, com redução por esforço axial e sem crédito de aumento de kv pelos enrijecedores. A rotina pressupõe ausência de outra carga localizada diretamente oposta na mesa superior.
- A triagem da seção do pilar e das chapas complementa o cálculo local. A verificação de 5.7.5 depende do travamento efetivo. Se o deslocamento lateral relativo entre mesas não estiver impedido, a flambagem lateral da alma deve ser verificada separadamente. O dimensionamento global das barras, a recomendação de 6.1.5.3, a rigidez do nó, os esforços fora do plano, a torção, a fadiga e a execução das soldas exigem avaliação própria.
- O domínio inicial de inclinação é de ±10°. Interferências aparecem na tela e no relatório. Geometrias fora do domínio admitem diagnóstico, com ressalva explícita. Dimensões que eliminam totalmente um cordão impedem o cálculo desse modelo. Não há aprovação automática para projeto.

## Referências e reprodução

A base de cálculo é a ABNT NBR 8800:2024, com Errata 1 de 2025, itens 5.2, 5.3, 5.4.3, 5.7, 6.1.5, 6.2 e 6.5. O AISC Design Guide 39 (2023), capítulo 5, p. 148, ilustra a parcela excedente em enrijecedores de uma ligação com chapa de topo. Usa-se essa comparação apenas como apoio conceitual. A montagem soldada direta e a envoltória dos dois modelos de solda são hipóteses próprias desta rotina.

Rode `python -m pytest -q tests/test_joelho_referencia.py tests/test_joelho_catalogo.py tests/test_joelho_uso.py`. Os testes incluem reconstrução de forças e momento, integração numérica independente das oito linhas, mudança de regime perto da ponta, painel, casos W e HP, alteração de dimensões, importação de projeto e conferência das duas memórias. A conferência numérica das expressões não substitui validação experimental ou comparação independente da ligação completa.
