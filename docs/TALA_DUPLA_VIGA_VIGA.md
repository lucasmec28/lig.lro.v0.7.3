# Duas talas na alma de uma viga · VV R01

No catálogo, abra **Alma de viga · duas talas**. O projeto tem identificação própria no JSON. O apoio é unilateral, a 90°, em perfis I do catálogo. A chapa central retangular recebe dois filetes de oficina na alma da principal. A secundária termina antes da chapa e fica separada dela pela folga g. Duas talas iguais cobrem a junta. Um enrijecedor oposto pode ser incluído na principal.

## Roteiro de conferência

1. Escolha uma das três montagens e pressione **Usar exemplo viga–viga**. Confira os perfis, os aços e as cotas de nível. O desnível positivo abaixa a apoiada.
2. Informe V positivo para cima e N positivo para tração, já majorados e aplicados no meio da folga. Inverta V para conferir os dois grupos. Ações abaixo de 45 kN, quando aplicável a opção, conservam a direção da resultante na conferência adicional. O arquivo guarda os valores originais.
3. Verifique as interferências das mesas, os alívios de canto, a distância da tala ao filete e o acesso radial. Os limites de cada campo mantêm as outras entradas fixas. Confira também o acesso axial real e as tolerâncias de fabricação. Ajustes sugeridos devem ser aplicados explicitamente. É possível desfazê-los.
4. Para N de tração, informe a menor distância livre longitudinal da linha de centro da conexão a uma extremidade da principal. Confira a suficiência da área livre de painel.
5. Gere o Word e baixe o JSON e o SVG. A detalhada inclui as equações, posições dos parafusos, braços, ações e resistências. Reabra o JSON no mesmo cartão.

## Modelos usados

Os eixos são x da alma da principal para a secundária e y positivo para cima. Com L igual à projeção da chapa central e e igual à borda horizontal, os momentos referidos aos centroides dos dois grupos são +V(e+g/2) e −V(e+g/2) para a mesma ação transferida. Cada grupo recebe a força integral em corte duplo. A simetria em y conserva os máximos dos módulos das forças ao inverter o sinal desse momento. Os filetes na raiz recebem N, V e V(L+g/2). O cálculo não soma novamente o momento dos parafusos.

As resistências locais dos parafusos, ligamentos, blocos, chapa central, alma conectada e talas usam a base comum da [ligação com duas talas](DUAS_TALAS_R02.md). No plano dos furos da chapa central o braço é e+g/2. A raiz não é perfurada e usa o braço L+g/2. A extensão inteira é considerada na referência de estabilidade. O braço da força axial na seção recortada inclui a mudança de centroide.

- **Recortes.** A seção líquida desconta os furos. A verificação usa a maior excentricidade entre as seções bruta e líquida. O raio não contribui para a área resistente. Para o recorte simples é usado o procedimento de Dowswell e para o duplo uma comparação com barra chata conforme F11, com Cb = 1. A combinação linear dos índices é suplementar. Para compressão no recorte, a hipótese de faixa isolada exige conferência específica.
- **Apoio.** Considera-se uma altura de alma igual à da chapa no corte localizado. Para punção, o fluxo transversal devido ao momento local é comparado com o limite da alma por analogia ao SCI P358. A parcela axial somada pelo módulo é uma extensão de engenharia. A referência de plastificação sob tração isolada usa linhas de escoamento. A combinação com momento e a compressão perpendicular à alma permanecem sujeitas a verificação de painel. O app explicita essa pendência.
- **Enrijecedor oposto.** A rotina conserva a solicitação inteira na alma e ensaia, separadamente, a transferência integral pelo reforço, suas soldas e as mesas. O braço do cortante inclui o alívio até o início do filete na mesa e metade da extensão útil. Essa comparação não redistribui as ações por rigidez. Confira a transferência através da alma e o comportamento das mesas no detalhe.
- **Escopo.** O giro da ligação, a estabilidade do conjunto e a superposição das ações globais, inclusive torção da principal, pertencem ao projeto da estrutura. O índice apresentado cobre os mecanismos calculados. A existência de uma pendência, mesmo com índice menor que 1, deve ser avaliada no projeto.

## Casos reproduzíveis

| Vigas | V e N em kN | Resultado para comparação |
|---|---:|---|
| W360 × 39,0 na W410 × 38,8 | +45 e 0 | η = 0,598 no metal-base da chapa. O momento na raiz é 4,95 kN·m. |
| W310 × 32,7 na W530 × 82,0 | +32 e +5 | η = 0,680 com força mínima. Recorte de 40 mm e trecho reto de alma de 252 mm. Conferir a interação no painel. |
| W460 × 74,0 na W460 × 74,0 | −80 e −12 | η = 1,079 na referência de transferência pelo enrijecedor. Exemplo intencional de limite excedido. |

## Referências de cálculo

ABNT NBR 8800:2024, versão corrigida 2025, itens 5.3, 5.4 e 6.1 a 6.5. AISC 360-22 F11 e AISC Manual 16, Parte 9. [SCI P358, verificação 10](https://steelconstruction.info/upload/Wiki-Files/a/a9/SCI_P358.pdf#page=138). [Kapp, ligação de alma em tração direta](https://ej.aisc.org/index.php/engj/article/download/1288/1287). [Dowswell, recorte simples](https://ej.aisc.org/index.php/engj/issue/download/209/23#page=31) e [Dowswell e Whyte, recorte duplo](https://www.aisc.org/globalassets/continuing-education/ssrc-proceedings/2013/localized-web-buckling-of-double-coped-beams.pdf). Essas referências apoiam verificações de componentes. Não há uma validação experimental específica desta montagem completa com duas talas.
