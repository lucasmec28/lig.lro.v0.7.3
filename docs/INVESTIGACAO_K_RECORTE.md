# Diagonal W com mesas recortadas · investigação do K local

13/12/2026 · WWG-R04 · Estudo de sensibilidade à compressão

**Decisão.** O modo automático continua com K = 2,0 para o recorte e K = 1,20 para a faixa do gusset. A primeira hipótese representa um balanço ideal. A informação disponível sobre as restrições reais é insuficiente para calibrar um único valor para a montagem. Nenhum fator foi alterado.

## Caso reproduzido

Na geometria de referência, diagonal W 200 × 52,0 (H), coluna W 460 × 60,0 e ângulo de 54°, o recorte mede 40 + 2 × 70 + 40 + 10 = 230 mm. Os parafusos estão em três posições longitudinais a 50, 120 e 190 mm do retorno das mesas. O exemplo de comparação usa duas linhas transversais, aço A572 Gr.50, N de compressão de 45 kN e o recorte do aplicativo. O comprimento da diagonal inteira não define o comprimento local. A estabilidade global segue no modelo da estrutura.

A seção retangular equivalente do programa usa largura 206 mm e espessura 7,9 mm. Verificar no detalhe se resta toda essa altura na espessura indicada. Consideram-se E = 200.000 MPa e fy = 345 MPa. Na direção fora do plano, I = 206 × 7,9³/12 e r = 7,9/√12. Para K = 2,0, Le = 460 mm. A relação Le/r vale 201,71 e a relação geométrica 230/r vale 100,85. O item 5.3.7.1 apresenta uma recomendação para as barras comprimidas com base no comprimento destravado. A distinção entre distância física, comprimento equivalente e o modelo da faixa local deve ser registrada no projeto. O índice de resistência abaixo não dispensa essa análise.

| K ensaiado | Le (mm) | Ne (kN) | NRd local (kN) | 45/NRd |
|---:|---:|---:|---:|---:|
| 1,50 | 345 | 140,36 | 111,91 | 0,402 |
| 2,00 | 460 | 78,96 | 62,95 | 0,715 |
| 2,10 | 483 | 71,61 | 57,10 | 0,788 |
| 2,20 | 506 | 65,25 | 52,02 | 0,865 |
| 2,40 | 552 | 54,83 | 43,71 | 1,029 |
| 2,50 | 575 | 50,53 | 40,29 | 1,117 |

O ramo flexional fora do plano governa a tabela, com Ne = π²EI/(KL)² e NRd = χAg fy/1,10. Nesse intervalo, χ = 0,877 Ne/(Ag fy). Para 45 kN, o índice atinge a unidade em K ≈ 2,365. Trata-se de um limiar do exemplo. Fixar o K por esse limiar inverteria a lógica de cálculo.

## Rigidez e transferência longitudinal

O estudo usa elementos de viga-coluna de Euler–Bernoulli com funções cúbicas de Hermite para a flexão fora do plano. A matriz geométrica provém da integral do quadrado da derivada do deslocamento, ponderada pela fração de N em cada trecho. O primeiro autovalor positivo de (Ke + Kmolas) v = Pcr Kg v fornece K equivalente = π√(EI/Pcr)/L. Admitir N uniforme até a extremidade ou remover parcelas ao longo das estações altera a própria matriz Kg. Toda a comparação usa L = 230 mm.

A mola de giro da raiz é normalizada por EI/L = 7,360 kN·m/rad. As molas de translação são normalizadas por EI/L³ = 139,13 N/mm. Os valores são paramétricos. A mola transversal no centro do grupo representa a flexibilidade conjunta da união e do gusset, que podem ser modelados em série num único grau de liberdade com rigidez 1/(1/kunião + 1/kgusset). As rigidezes dos componentes e do W contínuo não foram medidas. A mola de ponta dos testes ideais atua em x = L e a de grupo em x = 120 mm. A rotação na ponta é livre nos casos tabelados.

| Transferência | Giro na raiz | Translação na raiz | Contenção transversal adicional | K equivalente |
|---|---:|---:|---|---:|
| N constante | fixo | fixa | livre | 2,0000 |
| N constante | 10 | fixa | livre | 2,1987 |
| N constante | 3 | fixa | livre | 2,6346 |
| N constante | 10 | fixa | 1 na ponta | 1,8414 |
| 3 estações | fixo | fixa | livre | 1,1252 |
| 3 estações | 10 | fixa | livre | 1,3012 |
| 3 estações | 10 | fixa | 1 no grupo | 1,2583 |
| 3 estações | 10 | 1 | 1 no grupo | 1,2792 |
| 3 estações | 1 | fixa | livre | 2,4871 |

Na transferência igualmente dividida, as frações de N, da raiz para a ponta, são 1, 2/3, 1/3 e 0. A descarga da alma ao longo do grupo favorece a estabilidade. A rotação na raiz pode eliminar esse benefício. A distribuição real depende das folgas, do contato, da disposição dos furos, do aperto e da rigidez dos componentes.

## Verificação e aplicação

Execute na raiz do repositório com as dependências do app e pytest instalados.

    python estudos/k_recorte.py
    python -m pytest -q tests/test_k_recorte.py

Os testes conferem engaste–livre, biarticulado, engaste–articulação, biengastado, descarga pontual e, para a mola de giro com ponta livre, μ tan μ = kθ L/EI e K = π/μ. As malhas de 23 e 46 elementos diferem em menos de 0,000005 em K nos nove casos. O teste integrado compara o cálculo separado com o módulo WWG-R04 em oito valores de K.

A faixa unidimensional desconsidera o efeito das perfurações na rigidez, a deformação da placa em duas direções, acoplamento ao modo global, excentricidade unilateral, imperfeições, plastificação e escorregamento. Para justificar um K específico, extrair a rigidez do perfil contínuo e da ligação ou modelar o conjunto por cascas com vínculos representativos e transferência nos parafusos. Separar os modos do recorte, do gusset e da diagonal. Só converter Pcr em K se o modo for compatível com flexão da faixa. Para confirmar resistência, estudar imperfeições e efeitos não lineares. Os valores da tabela não servem como fatores recomendados para outros detalhes.

## Referências

- ABNT NBR 8800:2024, 5.3, 5.3.7.1 e 6.5.4(b). A Errata 1 de 25/02/2025 corrige a condição para Le/r > 25 e remete a análise de estabilidade elástica ou método tecnicamente aceito para determinar o comprimento.
- [Dowswell (2016), Stability of Rectangular Connection Elements, fig. 3](https://ej.aisc.org/index.php/engj/article/download/1106/1105#page=3). A analogia do balanço é para viga recortada. [Errata (2018), exemplos 1 e 2](https://ej.aisc.org/index.php/engj/article/download/1130/1129/1129). Os exemplos têm travamento lateral pela laje na seção de retorno.
- [Dowswell (2006), Effective Length Factors for Gusset Plate Buckling](https://ej.aisc.org/index.php/engj/article/download/877/876). Os fatores discutidos para a chapa de ligação dependem da geometria e do comprimento adotado. O recorte da diagonal é outro elemento.
