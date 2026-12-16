# W 250 × 44,8 · R27

A R27 resolve o contato da placa com um apoio deformável e verifica quanto a seleção das hastes com tração residual influencia o cone de concreto. A moldura continua laranja. O modelo tem verificações numéricas, ainda sem validação física independente do conjunto para aprovação automática.

## Como consultar

1. No catálogo, abra **Base W sem enrijecedores · flexão biaxial** e selecione **Modelo 3D · W 250 × 44,8 · R27**. A rotina por componentes permanece separada.
2. Em **Campanha calculada**, escolha um dos dez detalhes R27. Para reproduzir o caso biaxial, selecione **Bt44_5**, fuste centrado de 750 × 900 mm, altura de concreto de 900 mm, fck e f′c de 25 MPa e graute de 50 MPa. O embutimento é de 400 mm.
3. Confira os resultados para a rigidez nominal e a tabela de sensibilidade. A aba de ancoragem distingue o grupo de referência e o cone crítico. Consulte as duas memórias Word para identificar os avisos do detalhe. O quadro de comparação de soldas do acervo usa a referência rígida.
4. Para os outros detalhes ou ao alterar a altura de concreto ou o fck, use **Calcular apoio deformável e sensibilidade**. A consulta exclusiva do apoio rígido serve para reproduzir a referência anterior. Alterar a planta ou o deslocamento do fuste atualiza a ancoragem, pois essas grandezas não participam da estimativa de rigidez adotada.
5. Para outra solicitação, abra **Nova combinação** e clique em **Resolver pelo MEF**. Confira a identificação do modelo de apoio no resultado. O mapa e os esforços detalhados pertencem a uma solução individual.

## Rigidez de referência

O modelo usa uma mola unilateral em cada área tributária da face inferior. O deslocamento vertical é positivo para cima. A reação em N é `Pᵢ = k Aᵢ máx(−uᵢ, 0)`. O graute e o concreto formam um apoio equivalente, sem tração, atrito ou patamar plástico de pressão. Os pesos de integração consideram os quatro furos circulares. A soma das áreas tributárias é a área líquida. A área ativa resulta da solução do contato.

A estimativa usa mm, N e MPa. B e L são a menor e a maior dimensão da chapa. t é a espessura, d é o diâmetro de cada furo e h é a altura de concreto. A escala de rigidez segue a [nota técnica pública sobre o modelo de Winkler, pp. 3 e 6](https://assets-us-01.kc-usercontent.com/1ca05609-4ad1-009e-bc40-2e1230b16a75/4461c6d2-c6b8-4921-8f24-f0e3b377e7f6/Foundation_pad-Winkler_subsoil_model.pdf), com a limitação de área descrita abaixo.

| Grandeza | Expressão usada na R27 |
|---|---|
| Módulo inicial, agregado com coeficiente 1 | Eci = 5600 √fck até 50 MPa. Acima de 50 MPa, Eci = 21500 (fck/10 + 1,25)^(1/3) |
| Módulo secante estimado, ABNT NBR 6118:2023, 8.2.8 | Ec = mín(1, 0,8 + 0,2 fck/80) Eci. Domínio implementado de 20 a 60 MPa |
| Projeção auxiliar da chapa A36 | fjd = 0,6 × 2 × fck/1,5 e c = t √[250/(3 fjd)] |
| Área usada somente no cálculo de k0 | Aest = 4 B c + 2 c (L − c). Ak = mín(Aest, B L − π d²) |
| Rigidez nominal por unidade de área, N/mm³ | k0 = Ec / (1,85 √Ak) × [1 + 1/(h/(0,5 B) + 0,3)] |

O fator 2 na estimativa de fjd serve somente para estimar c. O controle de pressão não recebe esse acréscimo de resistência. O limite superior de Ak pela área líquida é uma escolha geométrica do estudo. Ak não redefine a área de contato nem a projeção do cone. Na placa de 340 × 470 mm com furos de 50 mm, h de 900 mm e fck de 25 MPa, k0 vale 40,877 N/mm³ com chapa de 32 mm e 39,475 N/mm³ com chapas de 44,5 e 50 mm. Nas duas últimas espessuras o limite de área atua.

Cada detalhe tem quatro soluções de equilíbrio, com 0,5, 1, 2 e 4 vezes k0. Esses multiplicadores são hipóteses de sensibilidade do estudo. A faixa não é normativa e não delimita todos os apoios possíveis em obra. A R27 toma o maior índice de cada verificação entre as quatro soluções, mantendo juntas as solicitações de cada cenário. O apoio rígido é apresentado separadamente. A mudança de atendimento ao limite unitário gera aviso de revisão. O pico de pressão é comparado à referência sem confinamento de 0,85 fck/1,4 como diagnóstico adicional.

## Grupo de hastes na transição

A referência do [ACI 318-19, 17.6.2.3.2](https://www.ocf.berkeley.edu/~chiep/wp-content/uploads/2024/01/CE-123-ACI-318-19.pdf#page=254) para o grupo e a excentricidade considera as hastes tracionadas. Uma reação quase nula pode alterar a geometria da união de projeções. O teste de subconjuntos conectados e a faixa numérica a seguir são precauções complementares do estudo.

- Com reações em N, a faixa é δ = máx(0,001 N, 0,0000001 × maior tração). Esse valor trata a escala do resíduo numérico. Não mede a incerteza física.
- Se houver ao menos uma tração acima de δ, o primeiro cenário usa as hastes acima desse valor. Para cada haste com |T| ≤ δ, combinam-se a inclusão e a exclusão da projeção, inclusive no limite T → 0 positivo. Um grupo sem demanda de tração não produz verificação de excentricidade. Sem hastes acima de δ, mantêm-se apenas as reações positivas existentes.
- Para cada cenário, calcula-se a união das projeções recortada pelas bordas, com excentricidade e subconjuntos conectados. A triagem conserva também a alternativa com todas as trações positivas sem filtro. A verificação do aço, a força de arrancamento individual, o corte e as reações do MEF mantêm seus valores originais.
- U_ref corresponde ao cenário inicial, U_bruto às trações positivas sem filtro e Uanc ao maior índice da ancoragem após a interação com o corte. Se U_min ≤ 1 e Uanc > 1, a tela e as memórias pedem revisão. Essa envoltória admite projeções cuja mobilização física pode não ocorrer.

Em **Bt44_5**, com N = −100 kN, Mx = My ≈ 10,607 kN·m, Vx = 12 kN, Vy = −16 kN, chapa de 44,5 mm e filetes de 10/6 mm, a haste 4 apresentou 0,000150 N para δ = 0,006114 N em k0. As hastes 1, 2 e 3 compõem o grupo de referência. No fuste de 750 × 900 mm, o subconjunto crítico contém as hastes 1 e 4. Os índices dos cones desenhados são 0,795 e 1,028. A ancoragem com interação passa de 0,921 para 1,067. Mesmo desativando a triagem de subconjuntos, o índice passa de 0,873 para 1,008. No mesmo caso, os filetes exigem revisão por Uq = 1,145 e Uloc = 1,592.

O [teste local da arruela](Arruela_R27.csv) mantém a chapa deformada e procura o plano mais baixo que não intercepte os nós sob a arruela rígida e livre para girar. Um dos 48 pontos reagiu sob a quarta arruela. A cota mínima do centro foi −0,02517 mm em k0, compatível com acomodação sem alongamento da haste. O teste verifica os nós da malha com a superfície fixada. A ligação inteira não foi reequilibrada nesse teste local.

## Alcance das verificações

Valem os critérios de solda e as convenções da [R25](BASE_W250_R25.md). A transferência é integral pelas soldas, sem crédito por redistribuição. Uq verifica a força por comprimento nos filetes. Uloc é o controle adicional do pico de tensão na garganta. UPT é a interação seccional em estudo para penetração total. A compressão de 400 kN com filetes de 11/6 mm ilustra a diferença entre os controles. Com chapa de 32 mm, o maior Uq é 0,793 e o maior Uloc é 1,125. Com chapa de 44,5 mm, esses máximos são 0,631 e 0,898. São comparações numéricas de solda, sem aprovação global da ligação.

Consideram-se arruelas soltas, graute integral, quatro hastes em contato radial imediato para o corte e furos reais no detalhe. Confirmar a transferência construtiva, arruelas, tolerâncias, graute, armaduras e compatibilidade das ações e resistências no projeto. Não há crédito automático para armadura de ancoragem. Ficam fora da conclusão a resistência global do fuste, a fundação, o solo, a rigidez global do engaste e a verificação completa do metal-base e das arruelas.

## Reproduzir a campanha

A [tabela em CSV](Campanha_W250_R27.csv) reúne dez detalhes, quatro soluções deformáveis e uma referência rígida para cada detalhe, avaliadas em três plantas de fuste. As 150 linhas usam 40 soluções deformáveis distintas. As plantas são 700 × 800, 750 × 900 e 800 × 950 mm. A série confere assinaturas, área, lei de contato, pressões, resultantes e momentos. Nos apoios deformáveis, os maiores resíduos externos foram 0,0000672 N e 0,141 N·mm. Essas conferências verificam a consistência numérica.

Com Python 3.12, a partir da pasta de app.py, mantenha os arquivos ZIP internos. O recálculo dos sólidos pode usar vários GB. Execute sem otimização que suprima as asserções.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Em outro terminal, use a primeira conferência para ler os resultados arquivados. A opção de recálculo resolve novamente o detalhe indicado e compara os índices. Para recalcular todos, substitua T1_11_6 por todos. O último script refaz os testes geométricos das quatro arruelas e atualiza a tabela de oito linhas.

```bash
python -m pip install pytest
python -m pytest -q tests/test_w250_apoio27.py tests/test_w250_transicao27.py
python estudos/r27_conferir.py --saida conferencia.csv
python estudos/r27_conferir.py --recalcular T1_11_6 --saida conferencia_mef.csv
python estudos/r27_arruela.py
```
