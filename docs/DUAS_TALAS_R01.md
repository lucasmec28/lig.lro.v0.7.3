# Viga na alma da coluna com duas talas · R01

> Documento histórico. Para o escopo atual e o roteiro de uso, consulte a [R02.1](DUAS_TALAS_R02.md). As instruções sobre o preenchimento de dados de giro e rigidez só se aplicam às versões anteriores.

No catálogo, abra **Alma de coluna · duas talas**. O exemplo **W360 → HP250 · grupo interno · folga de 10 mm** usa a nervura retangular rente à face da coluna. A projeção adicional u vale zero. Quando u é positivo, continua em uso a análise anterior, com os limites próprios da nervura com extensão.

## Como ler o resultado

A força axial N é positiva em tração e negativa em compressão. Informe N e V já combinados e majorados, conforme as setas e unidades da tela. A rótula nominal fica no meio da folga. A viga transmite os esforços pelas talas, sem apoio direto na coluna. O modelo recebe N e V no plano da alma. O momento local decorre das excentricidades.

O exemplo inicial tem N = 2 kN e V = 11 kN. Com a opção de resistência mínima ativa, a conferência de 45 kN mantém a direção e o sentido da resultante, conforme 6.1.5.2 da ABNT NBR 8800:2024, versão corrigida 2025. Assim, a segunda avaliação usa N = 8,050 kN e V = 44,274 kN. O JSON preserva os esforços informados.

| Peça no exemplo | η com a entrada | η com 45 kN | Critério que governa a conferência |
| --- | ---: | ---: | --- |
| Horizontal superior | 0,689 | 2,773 | Tensões elásticas na faixa entre mesas |
| Horizontal inferior | 0,584 | 2,349 | Tensões elásticas na faixa entre mesas |
| Alma da coluna | 0,250 | 1,0049 | Faixa transversal sob a nervura |
| Nervura | 0,071 | 0,443 | Referência de estabilidade da seção bruta |
| Mesas da coluna | 0,039 | 0,155 | Corte local junto à solda do horizontal |

O exemplo resulta em **limite do modelo excedido**. A flexão fora do plano da chapa horizontal superior de 9,525 mm governa na hipótese de Timoshenko. O aviso registra que há índices acima de 1,00 sob essas hipóteses. A seção e as ações simultâneas aparecem no quadro de cortes críticos e na memória Word. O aplicativo usa valores sem arredondamento para as comparações.

## Hipóteses de cálculo

O aplicativo compara um grupo de soldas em três bordas e uma barra vertical biengastada com as formulações de Euler–Bernoulli e de Timoshenko. Em cada hipótese, verifica as seis resultantes na face da alma da coluna. O equilíbrio inclui a solda vertical direta no modelo de três bordas e os momentos distribuídos ao longo das soldas. Cada verificação conserva os esforços simultâneos da sua hipótese e do seu corte.

- **Nervura**. A pesquisa percorre os trechos entre horizontais, os dois lados de cada força concentrada, os furos, as pontes e os ligamentos. A seção líquida desconta a corda correspondente à posição do corte. São verificados também os blocos em U até a borda livre. O cálculo nominal em seções e o contato direcional são complementares. Para uma força dirigida à junta soldada, o teto de contato isolado exige comprovação adicional do caminho local.
- **Horizontais**. As reações das soldas em U são integradas nos dois semivãos. Os cortes consideram flexão nos dois planos, cisalhamento e torção livre. Na região do alívio usa-se a largura reduzida. O par de chapas do lado oposto da alma fica sem crédito resistente.
- **Coluna**. A avaliação local inclui a faixa sob a solda vertical e cortes na alma e nas mesas junto às soldas dos horizontais. A faixa unitária de alma projeta o fluxo no plano médio. Verificar separadamente a excentricidade do fluxo tangencial, as interações do painel e a superposição com os esforços globais.
- **Montagem e giro**. O espaço axial por lado é medido a partir da face externa da tala. O giro relativo é informado em mrad. O cálculo confere interferências geométricas, compara a demanda com a capacidade demonstrada para o detalhe sob carga e avalia a rigidez relativa informada. Valores zero nos novos campos indicam dados ausentes. A análise de interferências por si só não demonstra ductilidade.

Os critérios de resistência indicam as seções aplicadas da ABNT NBR 8800. A distribuição de esforços, as faixas elásticas e o percurso idealizado de rotação são hipóteses suplementares de engenharia. A referência de estabilidade usa a seção maciça e o complemento da ANSI/AISC 360, F11. A influência dos furos, a rigidez dos vínculos e a estabilidade acoplada da montagem exigem validação própria. O resultado local permanece condicionado a essas premissas.

## Verificação e distribuição

Execute `python -m pytest -q tests/double_cover` na raiz com as dependências do aplicativo e pytest instalados. O teste de entrega abre o catálogo, recupera um JSON anterior à R01, verifica a preservação das ações, confere os dois modos de Word e lê o SVG. Os testes de equilíbrio cobrem tração, compressão, inversão de V, casos puros e o mínimo de 45 kN.

No GitHub, a entrada confere os arquivos de `double_cover_overlay/lro` com SHA-256. Para a versão portátil, execute `python build_w_gusset_overlay.py` em uma cópia do repositório completo. Reúna `app.py`, `codigo_lro.zip`, `dg39_candidate.zip` e `requirements.txt` dessa mesma cópia.
