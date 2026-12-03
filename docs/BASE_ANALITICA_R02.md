# Base W com duas chapas laterais · revisão analítica 02

Esta revisão aplica as premissas de resistência para a fase definitiva após a cura. O graute recebe toda a compressão, a porca inferior serve ao nivelamento e a rigidez do engaste em serviço saiu do escopo. Os resultados de contato e tração continuam sensíveis à relação entre a rigidez do graute/bloco e a rigidez axial das hastes. Com momento ou tração pode ocorrer abertura parcial ou levantamento integral.

## Furo alargado e cisalhamento

Informar o furo executado separadamente do diâmetro nominal da haste. A área do furo é descontada do graute. Um polígono regular de 64 lados com área igual à do círculo representa cada abertura na integração. Não há malha de elementos finitos.

O modo de contato direto inicialmente selecionado corresponde à hipótese do projetista de engajamento simultâneo para o cálculo. Com arruela solta e folga executada, a tolerância de locação pode concentrar o cortante nas primeiras hastes que encostam. A resistência de uma montagem nessa situação requer verificar o deslizamento e o conjunto de hastes efetivamente engajadas. O detalhamento com arruelas de chapa de furo padrão soldadas à placa constitui outra opção. Conferir o ajuste, a arruela, a solda e a flexão da haste. Nenhuma dessas opções atribui resistência ao atrito. O DG1 trata o assunto no §4.3.3, pp. 33–34. Ver também ABNT NBR 8800:2024, §§6.3.3.3 e 6.7.2.3–6.7.2.5.

## Cone de concreto em tração

O modelo atende à verificação isolada de ruptura por cone em concreto normal fissurado, com hastes concretadas, para esforços estáticos. Não há crédito nem dimensionamento de armadura. Informar o tipo de extremidade, f′c cilíndrico, o embutimento efetivo, a altura do bloco e as posições das quatro faces livres. O bloco retangular pode estar excêntrico em relação à placa. A modelagem de contato exige apoio sob o contorno da placa. Para o caso com chapa inferior, considerar dispositivo individual por haste e confirmar que a chapa, a porca e as roscas desenvolvem a força. Uma chapa comum de ancoragem pede tratamento próprio.

O cálculo usa o método CCD descrito no AISC DG1, 3ª edição, §4.3.2, e no ACI 318-19(22), §17.6.2. A solicitação é a soma das trações das hastes do grupo ativo. O algoritmo agrupa as hastes com espaçamento inferior a três embutimentos e também verifica a solicitação individual. As projeções retangulares são recortadas pelas bordas e somadas por união. Para agrupamentos incompletos, conta-se apenas a área coberta pelas projeções. O fator de excentricidade em flexão oblíqua é o produto das duas parcelas de eixo. Para três ou mais bordas próximas, aplica-se o embutimento de cálculo limitado conforme §17.6.2.1.2. O relatório de cada grupo indica o embutimento usado, a área, os fatores de borda e excentricidade, a força e a resistência.

O fator de resistência para o cone é 0,70. Os fatores de fissuração e fendilhamento da equação do cone para o caso adotado são unitários. Empregam-se os coeficientes da edição em unidades americanas, com conversão de unidades na entrada e na saída. A opção de cabeça ou porca inclui a expressão alternativa para ancoragem com cabeça no intervalo de 11 a 25 pol. As demais extremidades usam a expressão básica. O índice do cone usa a tração do modelo de placa rígida. A eventual alavanca da placa altera essa solicitação.

É preciso conferir separadamente os critérios geométricos de instalação e fendilhamento do §17.9, o arrancamento local, a ruptura lateral, a ruptura de borda ao corte, o pryout e a interação no concreto. A omissão de armadura da resistência do cone também não dimensiona o bloco de fundação para flexão, cisalhamento ou outras ações globais.

## Conferências numéricas

| Referência | Resultado |
|---|---|
| DG1, Exemplo 4.7-9, pp. 110–112 | Duas hastes em tração, separação de 6 pol., hef = 12 pol., f′c = 4.000 psi, concreto fissurado. Para 47,0 kip de solicitação, o guia publica 51,7 kip de resistência com arredondamentos intermediários. Com a geometria integral o programa obtém 51,98 kip, diferença de 0,54%. |
| ACI 318-19, Fig. R17.6.2.1.2 | No exemplo com três bordas próximas, hef real de 5,5 pol., a rotina obtém h′ef = 4 pol. e ANc = 200 pol.². |
| Roark, 4ª ed., cap. 10, tabela X, caso 36, p. 225 | Para placa quadrada simplesmente apoiada nas quatro bordas, sob pressão uniforme, o coeficiente de tensão de centro é 0,2874 no livro e 0,28732 pela aproximação de Ritz com funções de Navier. Para razão de lados 2, são 0,6102 e 0,61010. A flecha adimensional do retângulo de razão 2 difere cerca de 0,36% do valor tabulado. |

## Placa, chapas laterais, soldas e W

O ensaio pelo caso 36 controla flexão de um painel idealizado. A etapa para o detalhe real é representar as linhas ligadas à alma, às mesas e às duas laterais, a área de transmissão da tração na arruela e as rigidezes das hastes. Resolver a deformação da chapa, a compressão unilateral do graute e a alavanca na mesma combinação. Verificar a convergência das trações e das reações de linha e o equilíbrio de forças e momentos. A comparação dos painéis com o Roark permite desenvolver essa etapa sem recorrer a MEF.

O material *Bases de Pilares*, exemplos 5B e de placa enrijecida, fornece verificações por setores e exemplos de esforços nos enrijecedores. Usar as condições de apoio e a carga do respectivo exemplo. Para as duas chapas laterais contínuas, o Exemplo 5 do SCI P122, figuras 51–56, trata explicitamente a seção da chapa, sua estabilidade e suas soldas no caso simétrico em um eixo. Na ligação biaxial, obter as forças de cada lateral do modelo compatível. Confrontar as soldas, incluindo a penetração total onde especificada, e o metal-base com a NBR 8800, §§6.2 e 6.5. Aplicar §5.7 aos efeitos localizados pertinentes nas mesas e na alma do W. A verificação completa desses componentes permanece em desenvolvimento.

Os controles podem ser reproduzidos com `node --test tests/base_analitica.test.cjs tests/base_painel_ritz.test.cjs`.
