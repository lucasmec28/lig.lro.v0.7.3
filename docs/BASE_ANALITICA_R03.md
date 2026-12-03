# Base W · ancoragem por porca e contato após o deslizamento

A revisão 03 incorpora o detalhe escolhido para o aplicativo. A haste é uma barra reta concretada com porca no pé. A arruela superior é solta, o furo da placa é alargado e o corte chega à haste por contato após consumir a folga. Na fase definitiva o graute recebe toda a compressão e as porcas de nivelamento ficam fora da resistência. O cone usa apenas a resistência do concreto normal fissurado, sem contribuição de armadura. A verificação de rigidez do engaste em serviço está fora do escopo.

## Tabela de referência

O diâmetro comercial em polegadas seleciona o furo inicial da placa e mostra as dimensões de referência da arruela, h1, a espessura de graute, fck mínimo e Nb mínimo. A fonte é a ABNT NBR 8800:2024, Tabela 18, **substituída pela Errata 1 de 25/02/2025**, na correção da página 104. Por exemplo, para 3/4 pol., df = 33 mm, arruela de 50 × 50 × 6,3 mm e Nb,mín = 900 mm. A imagem da edição inicial apresenta 800 mm nessa última coluna. O furo da arruela segue a nota c. Ele não é a folga usada para a transmissão do corte quando a arruela é solta.

A nota a delimita o detalhe tabelado a barras ASTM A36, arruelas especiais com fy de 345 MPa e grupos de quatro a oito chumbadores. A nota d requer solda da arruela quando ela for necessária para transferir o esforço cortante às hastes. A nota h trata da armadura mínima do bloco. O aplicativo usa as dimensões como referência construtiva e verifica o cone por ACI/DG1. O bloco sem crédito de armadura e o corte direto adotado têm enquadramento distinto do atendimento integral à configuração tabelada.

## Corte após o deslizamento

O cálculo considera duas translações e um giro de corpo rígido em planta. Cada haste recebe força normal de contato com a parede do furo após vencer a folga radial. Para a haste i, o deslocamento do centro do furo relativamente à haste é o desvio inicial mais a translação e a parcela de giro. Se o seu módulo excede a folga, a força é a rigidez lateral equivalente vezes o excedente e atua na direção desse deslocamento. A resultante fecha Vx, Vy e Mz. A arruela solta não tem rigidez horizontal neste modelo e o atrito é desprezado. As posições nominais das hastes são usadas como braços no equilíbrio.

O formulário aceita uma rigidez horizontal efetiva comum em kN/mm e uma posição inicial relativa em x e y por haste, na ordem da planta. Com o campo vazio, as hastes ficam centradas. A rigidez ilustrativa é 20 kN/mm. Para aplicação a uma base real, caracterizar a flexibilidade lateral da haste no graute e no concreto e o braço até a restrição. Usar posições medidas ou cenários de desvio compatíveis com as tolerâncias de locação e montagem. Uma resposta com posições desconhecidas é condicional ao cenário escolhido. O DG1 §4.3.3, pp. 33–34, descreve o engajamento desigual em furos alargados.

Na combinação ilustrativa Vx = 48 e Vy = −36 kN, sem torção e com seis hastes de 3/4 pol. em furos de 33 mm, a folga radial é 6,975 mm. Com hastes centradas, após o contato cada uma recebe 10 kN. Como teste de sensibilidade, desvios em mm de (5,0), (0,2), (−1,0), (0,2), (0,−2) e (4,−2) mobilizam duas hastes e elevam o maior índice de interação do aço de 0,604 para 1,151 no exemplo com N = +84 kN. Esses desvios são ilustrativos.

## Embutimento e modos resistentes

Informar hef do topo do concreto estrutural até a face superior de apoio da porca embutida. A camada de graute fica fora desse comprimento. A dimensão h1 da tabela e o comprimento citado na nota h para o posicionamento da armadura não substituem automaticamente o hef do modelo CCD.

Para o cone, o usuário informa resistência cilíndrica do concreto, altura do bloco e distâncias do centro da placa às quatro faces livres. O módulo verifica agrupamento, bordas e excentricidade da tração resultante nos dois eixos. O uso de porca como cabeça concretada segue o exemplo 4.7-9 do DG1. O cone usa as trações atuais do modelo de placa globalmente rígida. Com a futura compatibilização da alavanca, as trações devem ser atualizadas também no cone. Arrancamento local sob a porca, ruptura lateral, borda ao corte, pryout e interação N–V no concreto têm verificações próprias. Para o arrancamento local, também são necessários o tipo e a área líquida de apoio da porca.

Os controles do painel por Rayleigh–Ritz, a referência do SCI para as chapas laterais e os exemplos de cone estão descritos na [auditoria anterior](BASE_ANALITICA_R02.md). A revisão 03 substitui as alternativas de corte e terminação mencionadas naquela revisão pelo detalhe escolhido acima.
