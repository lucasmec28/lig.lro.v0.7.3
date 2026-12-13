# Viga na alma da coluna com duas talas · R02.1

O detalhe inicial da [R01](DUAS_TALAS_R01.md) continua disponível. O cálculo da nervura rente à coluna usa u = 0. O resultado representa a verificação local sob as hipóteses indicadas na memória. Os quatro horizontais e a nervura compõem o conjunto soldado. A viga não se apoia diretamente na coluna.

## Escopo da R02.1

A rotação da ligação, a rigidez rotacional e a estabilidade do conjunto são avaliadas fora do aplicativo. Os campos dessas análises foram retirados do formulário e das tabelas de cálculo. Nos projetos antigos, os valores registrados são preservados no JSON para consulta e ficam fora dos índices e avisos. O filtro de espessura destinado somente à flexibilidade da emenda também saiu da seleção de estoque e dos avisos.

Permanecem as verificações locais das peças, inclusive a interação dos esforços nas talas e a referência de estabilidade da nervura. A folga de montagem, o acesso da ferramenta e as interferências são conferidos para a geometria de instalação.

## Como testar no catálogo

1. Escolha **Alma de coluna · duas talas**. Na barra lateral, selecione **W360 → HP250 · u = 0** e clique em **Usar exemplo de duas talas**. Confira a conversão dos esforços entre kgf e kN. V positivo aponta para cima neste detalhe e N positivo indica tração.
2. Troque a viga para W200 × 19,3 e mantenha a coluna HP250 × 62. A tala de 220 mm excede a altura livre de montagem de 150 mm. Com a folga de 10 mm, a alternativa de duas linhas com p = 70 mm, bordas de 40 mm e H = 260 mm resolve essa interferência. O índice do modelo continua acima de 1,00. Use **Desfazer ajuste de dimensões** para voltar às dimensões anteriores.
3. Selecione W310 → HP250 com V = 45 kN. Compare 44,99, 45,00 e 45,01 kN com N = 0. O mínimo mantém o sentido da resultante. Para V = N = 0 a direção fica indefinida e a memória de cálculo fica indisponível.
4. Em W460 → HP310, compare V = +80 kN e −80 kN com N = −25 kN. O horizontal crítico passa do inferior para o superior, com η = 0,810. Confira o acesso necessário para a montagem com a ferramenta real.
5. Em **Salvar projeto e memória**, baixe o JSON, o SVG e as duas versões do Word. As ações arquivadas são as de entrada. O resumo apresenta os índices, as condições de montagem, a geometria e os limites do método. A detalhada acrescenta as equações, os cortes, as hipóteses e as substituições.

## Como interpretar as sugestões

- A faixa de cada campo mantém os demais valores fixos. A opção conjunta testa também mudanças de linhas, passo, bordas e H. Essa busca é limitada, prioriza passos de 5 mm e só se aplica a u = 0 com condição de exposição definida. A falta de uma sugestão não esgota as soluções possíveis.
- A altura mínima de meia viga é uma hipótese do modelo. Limites de ferramenta e folga são de montagem. A verificação da distância até a borda soldada da nervura constitui uma triagem conservadora e admite revisão do detalhe.
- O espaçamento mínimo considera o passo vertical e a distância horizontal 2e + g entre furos na mesma tala. O máximo vertical depende da peça mais fina e da condição de exposição. Nos projetos antigos sem indicação, a R02 preserva a opção de elementos pintados ou sem exposição à corrosão. Confirme-a em **Materiais e critérios**. Ver ABNT NBR 8800:2024, versão corrigida 2025, 6.3.9 a 6.3.12, Tabela 16 e 6.3.3.3.
- A sugestão de espessura verifica compatibilidade de estoque com o aço, os calços e os filetes selecionados. Para filete convencional, a faixa de perna considera o limite da borda e L/4. Consulte 6.2.6.2. Confira a ferragem real, a ferramenta, a pega e o espaço de inserção pelo lado da montagem.
- O acesso axial depende da ferramenta e do parafuso. O valor zero mantém essa verificação em aberto quando necessária. Para u positivo, confira a convenção do cortante e o alcance da rotina anterior.

## Ensaios da revisão

Foram ensaiadas nove geometrias de W200 a W610 com 13 pares de ações por geometria e 13 trocas individuais no exemplo inicial. Entre os 130 casos, 119 produziram verificações numéricas, 9 tinham ações nulas e 2 tinham geometria inválida. Nos grupos de ensaio G foi usado um espaço axial de 65 mm como dado sintético. Os exemplos interativos deixam esse campo para o usuário.

Uma segunda varredura substituiu cada um dos 560 perfis do catálogo, primeiro como viga e depois como coluna. Em 31 trocas de viga e 22 de coluna o detalhe fixo produziu geometria inválida. Uma incompatibilidade com o exemplo não elimina o perfil de outros arranjos.

Para repetir os testes automatizados, execute `python -m pytest -q tests/double_cover` com as dependências do app e pytest. Para gerar o pacote portátil, execute `python build_w_gusset_overlay.py` numa cópia limpa do repositório e reúna `app.py`, `codigo_lro.zip`, `dg39_candidate.zip` e `requirements.txt` dessa cópia.
