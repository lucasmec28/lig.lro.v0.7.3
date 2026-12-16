# W 250 × 44,8 • Transferência integral pelas soldas • R17

No cartão **Base W sem enrijecedores · flexão biaxial**, selecione **Modelo 3D · W 250 × 44,8 · R17**. A entrada por componentes R03 permanece disponível. A R17 é uma triagem de resistência em validação, sem aprovação automática. O arquivo histórico continua com 52 casos. O seletor oferece os 51 sem apoio direto entre o W e a chapa. O ensaio C1ct é exclusivo da R11 e não serve para esta hipótese.

## Definição adotada

O MEF elástico da [R11](BASE_W250_R11.md) fornece as resultantes e o pico elástico da garganta. O eixo x é paralelo às mesas. No plano médio da chapa valem F = (Vx, Vy, −N) em kN e M = (−Mx, −My, 0) em kN·m. A compressão tem sinal positivo na entrada. O perfil transmite todas as ações pelas soldas. A chapa apoia-se unilateralmente na base rígida. A R17 não altera a força das hastes, a pressão de apoio nem as ações de um cordão com a reserva de outro.

Para filetes de pernas iguais a 90°, garganta a = d/√2. Para E70 com fw = 485 MPa e combinação normal, τRd = 0,60 fw / 1,35 = 215,556 MPa e qRd = a τRd / 1000 em kN/mm. As pernas de 6, 8 e 10 mm fornecem 0,915, 1,219 e 1,524 kN/mm. A referência é a ABNT NBR 8800:2024, versão corrigida, 6.2.2.2, 6.2.5.1 e Tabela 9, incluindo a avaliação por unidade de comprimento para solicitação não uniforme. Conferir separadamente o metal-base conforme 6.5. O procedimento de redistribuição é uma hipótese alternativa de análise sujeita a 6.1.1.3. Não se aplica ganho direcional, média em uma janela arbitrária ou desconto por contato.

Em cada um dos oito retângulos de garganta, o algoritmo busca um campo de tensões vetoriais de menor pico capaz de transmitir as três forças e os três momentos calculados no centro da face. O campo usa 24 × 24 subáreas de tensão constante, com refinamento se a faixa de cálculo alcança a unidade. São independentes os dois cordões externos, os quatro internos e os dois da alma. O centro da face está deslocado d/4 na horizontal e d/4 em altura a partir da raiz. Em cada direção os braços físicos entram no cálculo.

- Para cada subárea, o produto de sua área pela tensão dá a força. A soma dessas forças fornece F e a soma dos produtos vetoriais do braço pela força fornece M. A rotina verifica as duas somas em cada cordão e as seis componentes no plano médio.
- Uinf é um limite inferior obtido por trabalho virtual. Para as velocidades de corpo rígido v = v₀ + ω × r, o trabalho externo dividido por τRd vezes a integral de ‖v‖ fornece um limite inferior. O denominador é majorado por integração trapezoidal da norma convexa. A busca numérica melhora a estimativa. A validade do limite não depende de atingir o ótimo.
- Usup é o pico relativo do campo equilibrado construído. O algoritmo corrige os resíduos de equilíbrio e reconstitui as forças e os momentos no sistema global. Ulinha é o maior módulo da força resultante em uma faixa longitudinal dividido por sua extensão e por qRd. Os efeitos de flexão através da garganta podem elevar Usup acima de Ulinha. O pico de uma solução linear de referência é Uafim.
- Se Uinf supera 1, a hipótese de resistência é insuficiente. Se o intervalo inclui 1, a triagem é inconclusiva. Com Usup abaixo de 1, a existência de um campo equilibrado está demonstrada. Quando algum pico elástico local ou por comprimento alcança a referência, a conclusão fica condicionada à compatibilidade da redistribuição e à ductilidade. A classificação usa os valores sem arredondamento, com tolerância numérica de 10⁻⁹ na unidade.

O modelo não fornece a deformação plástica nem comprova a extensão mobilizada fisicamente. Não usar Usup como fator de carga da ligação. O corte admite contato simultâneo de quatro hastes com a chapa, sem atrito, chave ou crédito pela arruela solta. A execução dessa transferência precisa de comprovação. Permanecem as ressalvas da R11, inclusive fuste global, fundação e rigidez de engaste.

## Casos conferidos

Em Bt44_5 com malha H, E70 de 10 e 6 mm, porcas inferiores, hef = 400 mm e quatro hastes F1554 Gr. 55 de 1½″, o pico linear elástico é 1,135. O intervalo estático é 0,62907 a 0,62975. Esta leitura depende de redistribuição. No fuste de 700 × 800 × 900 mm, o índice da ancoragem local é 1,325. Com 800 × 950 × 900 mm, vale 0,919. O fuste ampliado é um cenário de comparação. A capacidade dos cones inclui superposição e bordas, sem crédito por armadura.

Uma segunda análise com continuidade elástica da garganta e apoio integrado deformável, em um modelo de pesquisa distinto, deu Usup = 0,793 com o mesmo passo de malha e o mesmo carregamento. A diferença expõe a sensibilidade à modelagem. O recuo e o ajuste da junta afetam o resultado. A moldura do cartão permanece laranja.

## Conferências externas

- [Wald e colaboradores no IDEA StatiCa, seção 4.3](https://www.ideastatica.com/support-center/verification-examples/fillet-weld-in-fin-plate-joint). O cálculo dos componentes reproduziu 21 valores da Tabela 4.3.2 sob N, V e M separados, com a resistência europeia de cada ação. Os valores ficaram de 0,57% a 7,06% acima do CBFEM publicado. Os resultados se referem a dois filetes em uma chapa de ligação.
- [Gomez, Kanvinde, Kwan e Grondin, 2008](https://www.aisc.org/media/2oyjh4hd/strength-and-ductility-of-welded-joints-subjected-to-out-of-plane-bending.pdf). Controle de flexão com corte em 77 ensaios de duas linhas equivalentes. A previsão usa a resistência do consumível dos ensaios. O contato físico dos corpos de prova limita a transferência da evidência.
- [Hilti PROFIS, manual europeu de 2019, seção 3.6.2](https://www.hilti.sk/content/dam/documents/pdf/e2/engineering/profis_engineering/ABP_Technical%20background%20%28Europe%29_English_Final.pdf#page=34). O elemento equivalente do fabricante tem cinemática própria. Seu limite de deformação não foi transferido. Não houve execução de software comercial neste W.

## Testes

Usar Python 3.12 com asserções ativas e os arquivos do checkout na mesma pasta.

```sh
python -m pip install -r requirements.txt pytest
python -m pytest -q tests/test_w250_r17.py
python -m streamlit run app.py
```

A exportação inclui relatórios Word, memória Markdown e JSON com vetores globais em kN/mm. O vetor de índice i em q_xyz_kN_mm representa o intervalo de iL/n até (i+1)L/n a partir da extremidade de menor x nas mesas e de menor y na alma. O JSON das entradas de uma nova combinação também pode ser usado com o comando da R11.
