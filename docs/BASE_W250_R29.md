# Base W biaxial sem nervuras · R29

Em **Modelo 3D · W 250 × 44,8 · R29**, marque ou desmarque **Arruelas superiores soldadas à placa**. Em **Campanha calculada**, o exemplo **Bt44_5** oferece os dois caminhos com campos próprios no apoio rígido e em quatro rigidezes deformáveis. Escolha o fuste de 750 × 900 mm, altura de 900 mm, fck = f′c = 25 MPa, graute de 50 MPa e perna da arruela de 6 mm para reproduzir a tabela abaixo.

A R29 mantém a moldura laranja. As verificações são locais, no regime estático, para quatro chumbadores iguais em retângulo centrado na chapa, sem torção, sem crédito de atrito e sem redistribuição plástica das soldas. As ações passam integralmente pelas soldas do perfil. O modelo não certifica execução, contato real, engaste global, estabilidade do fuste, fundação ou solo. A rotina por componentes R03 permanece separada.

## De onde vêm os resultados

- O MEF das novas combinações com corte externo recebe o caminho escolhido. Trocar a posição da transferência de corte exige novo equilíbrio. A perna do filete da arruela altera apenas sua resistência e o espaço necessário. A rigidez vertical do cordão não é acrescentada à mola axial da haste e à reação unilateral da arruela.
- Outros exemplos antigos preservam suas trações e seus campos do MEF. A tela e as memórias identificam a triagem posterior de corte. Para atualizar as ações internas, use **Editar uma cópia deste caso** e **Resolver pelo MEF**. Na ausência de cortante externo a distribuição de cálculo é nula. Eventuais forças horizontais autoequilibradas do contato radial histórico ficam em `referencia_mef` no JSON. O caso sem corte não determina a garantia de transferência de uma futura ação horizontal.
- O arquivo de entradas do MEF guarda o caminho quando há corte. As opções do pós-processamento e as verificações por haste são exportadas no JSON de resultados, em `r29`. Em modelos calculados sob demanda, a memória e os mapas representam o apoio nominal quando o estudo deformável está ativo. A tabela de sensibilidade controla a envoltória. A referência rígida permanece fora dos máximos.
- Os desenhos mostram as forças aplicadas ao concreto, em eixos locais. O laranja no perímetro da arruela representa a solda superior. A porca e a arruela de nivelamento inferiores não entram como apoio resistente.

## Caminho das forças

Adotam-se chumbadores ASTM F1554 Gr. 55 e flexão biaxial, fora da solução padronizada da Tabela 18 da ABNT NBR 8800:2024. O estudo alternativo segue a orientação de 6.7.1.1 e 6.1.1.3. Os limites do detalhamento e a necessidade de dispositivo próprio para transferir o cortante devem ser observados, especialmente em 6.7.2.3, 6.7.2.5 e na nota d da Tabela 18 com a Errata 1 de 2025. As dimensões da tabela para A36 permanecem identificadas como referência.

**Arruela solta.** Após a acomodação, o esforço Vx é dividido entre as duas hastes na face de sinal correspondente em x. Repete-se em y para Vy. Na haste comum atua a soma vetorial. Cada par é simétrico na direção transversal. Assim, as forças e o momento em torno de Z se equilibram. A transferência é modelada por pressões radiais proporcionais ao cosseno no semicírculo comprimido do furo, no plano médio da placa.

A regra de fileira acompanha o AISC Design Guide 1, 3ª edição, p. 33 e o [Tekla Structural Designer, 2026, AISC 360](https://help.trimble.com/doc/tekla-structural-designer/2026/ref_baseplatesaisc360). A extensão por componentes para corte oblíquo é uma hipótese da R29. Ela não prova quais hastes encostam primeiro. O modelo não simula o deslizamento ou sua reversão. A pressão na parede do furo alargado constitui uma verificação complementar. Não se atribui à arruela solta a garantia de mobilização conjunta.

**Arruela soldada.** Quatro arruelas iguais, furos próprios com diâmetro db + 1,5 mm, centragem na placa e soldagem perimetral às quatro bordas após o ajuste são premissas do detalhe. Cada haste recebe (Vx/4, Vy/4). O corte é transmitido ao contorno sobre a placa, com um binário de braço ta/2 até o centro da arruela. A resultante horizontal fica em z = (tp + ta)/2 acima do plano médio. Se a tolerância impedir a centragem ou se a solda for insuficiente, a repartição favorável fica condicionada à revisão do detalhe. A haste não é soldada.

**Hastes e concreto.** O controle elástico da seção de raiz usa e = tp/2 + graute + db/2 + z. Mantém-se a hipótese da R28 de balanço sem contenção lateral do graute. O exemplo 4.7-6 do DG1 adota outro mecanismo de flexão. O app conserva a interação geral de tração e corte. Na soldada, para o controle complementar adaptado de 6.7.2.5, com forças em N e dimensões em mm, adota-se

- α = 1,45 (tp + ta/2) fub γa1 / (db fyb γa2), com 517 e 379 MPa para o aço da haste e B = 1 + α².
- Vs,i = [√(B Fv,Rd² − (0,533 Ti)²) − 0,533 α Tmáx] / B. O segundo termo usa a maior tração simultânea entre as hastes. A capacidade é nula se a raiz ou o resultado forem negativos.
- VRd,i é o menor valor entre Vs,i, 5 db² (0,85 fck / 1,4) e a parcela disponível pela interação de tração e corte. A soma é informada junto aos limites individuais. Não há redistribuição se uma haste tiver capacidade insuficiente.
- Utransf envolve a raiz da interação quadrática das hastes, a pressão no furo que recebe o esforço e, para a arruela soldada, o limite de corte de cada haste. Uel verifica separadamente a flexão da rosca. A resistência da arruela inclui também a condição geométrica. O índice construtivo pode ser diferente de zero mesmo sem força aplicada.
- A [verificação complementar do concreto](../w250/Corte.md) conserva as projeções de borda e de grupo, o cone e a redução por sobreposição. A divisão por quatro nas hastes não dá crédito automático a quatro hastes na ruptura do concreto. O pryout recebe ainda uma conferência vetorial de excentricidade. A alternativa de armadura dedicada preserva o corte da mesma rigidez. Não há crédito automático pela armadura mínima.

Os esforços horizontais prescritos substituem o contato radial nas novas soluções com corte. Três restrições de movimento no plano retiram os modos de corpo rígido, descontadas as simetrias. O programa rejeita reação de estabilização de 0,01 N ou mais, erro global de força de 0,1 N ou mais e erro global de momento de 20 N·mm ou mais. O controle de convergência da R28 permanece ativo.

## Resultados reproduzíveis

Bt44_5 tem chapa A36 de 340 × 470 × 44,5 mm, hastes de 38,10 mm, embutimento de 400 mm, arruelas de 75 × 75 × 12,5 mm e filetes de 10/6 mm nas mesas e na alma. N = −100 kN, Mx = My = 15/√2 kN·m, Vx = 12 kN e Vy = −16 kN. A tabela usa o máximo em 0,5 k₀, k₀, 2 k₀ e 4 k₀.

| Controle | Solta | Soldada |
|---|---:|---:|
| Corte máximo na haste (kN) | 10,000 | 5,000 |
| Braço da haste (mm) | 101,3 | 129,8 |
| Haste Uel | 1,082 | 0,774 |
| Arruela superior, inclusive geometria | 1,277 | 0,833 |
| Filete da arruela | — | 0,716 |
| Metal-base do perfil e da chapa | 0,799 | 0,800 |
| Filetes do perfil Uq | 1,148 | 1,151 |
| Filetes do perfil Uloc | 1,595 | 1,600 |
| Ancoragem local sem crédito de armadura | 1,145 | 1,096 |
| Placa, von Mises linearizada | 0,382 | 0,384 |

**Rever os dois detalhes.** A solda superior muda o caminho e o braço do corte. A melhora da flexão da arruela vem da centragem nominal exigida na opção soldada, sem atribuir engaste à borda. Persistem excessos nas soldas do perfil e na ancoragem desse exemplo. A inclusão de uma haste com tração muito próxima de zero influencia a envoltória do cone. A conclusão do estudo utiliza o caso mais desfavorável.

- [Arruelas, porcas e filetes do contorno](ARRUELA_W250_R29.md)
- [Metal-base do perfil e da placa](METAL_W250_R29.md)
- [Resultados das dez soluções](Comparacao_W250_R29.csv)

Execute `python estudos/r29_comparar.py` para conferir o equilíbrio das forças e momentos a partir das dez soluções salvas e reproduzir o CSV. Execute `python -m pytest -q tests/test_w250_*.py` para verificar a rotina. As comparações analíticas e numéricas não constituem ensaio físico da ligação ou certificação independente de dimensionamento.
