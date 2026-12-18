# Topo de pilar W/HP com viga soldada · R03

Estudo analítico da ligação local entre almas coplanares, em ELU normal. A viga é contínua e admite espaço para executar a solda de contorno. Selecionam-se quatro chapas transversais de altura total ou a solução sem enrijecedores. A análise não usa elementos finitos, contato direto ou redistribuição plástica das solicitações nas soldas.

## Como interpretar a tela

- Informe ações simultâneas na face inferior da viga. N comprime o pilar, V aponta para a direita e M atua no sentido anti-horário quando positivos. Use kN e kN·m. Transporte os momentos até essa face se necessário.
- Informe o maior módulo axial adjacente ao painel, Nv, e o corte da parte direita sobre o nó, Vv, positivo na normal local ascendente. Campo vazio deixa o painel pendente. Vv zero pressupõe corte nulo. Nv zero assume axial nulo no trecho direito, com transferência tangencial integral ao outro trecho. Se 0 < 2Nv < |T₀|, confira o equilíbrio da combinação original. A rotina sinaliza a inconsistência e usa |T₀| para diagnóstico.
- A envoltória separa resistência, mínimos geométricos e comparação da viga sem as chapas. Cada critério indica a combinação determinante. Um critério ativo acima de 100% excede o limite mesmo com outros abaixo dele. A igualdade considera tolerância de oito unidades de precisão da máquina em U = 1, antes do arredondamento de exibição.
- A presença de pendência ou de geometria fora do domínio impede concluir a verificação. As memórias Word usam a mesma envoltória da tela. A resumida dispõe os dados e as verificações em duas tabelas. A detalhada inclui premissas, equações e substituições numéricas.
- O JSON v3 guarda entradas, combinações, condição de apoio e necessidade de confirmação das faixas. A leitura da v1 recalcula a posição a partir da geometria antiga. Na v2, refaça a confirmação do momento em relação a Mr e confira as faixas próximas à extremidade. Na v1 e na v2 o tipo de apoio começa como incerto. Mantenha uma cópia dos arquivos antigos para uso nas versões anteriores.

## Soldas nos enrijecedores

Cada par recebe a força integral F da respectiva mesa do pilar. Cada chapa recebe Pcp = 1 000 F/2 em N. Para altura H, largura b, recorte c e trecho L = b − c em mm, a analogia unilateral de [Mashayekh e Uang, UCSD SSRP 16-10](https://www.aisc.org/media/hsrndeef/experimental-verification-of-a-procedure-for-smf-continuity-plate-weld-design-mashayekh-and-uang.pdf) fornece Vcp = 0,60 b Pcp/(H − c). Equilibrar a chapa inteira posiciona a força a x = 0,60 b H/(H − c) da face da alma. A excentricidade é e = x − (c + L/2).

Adota-se distribuição normal linear e tangencial uniforme na soma dos dois filetes de uma chapa. Para −L/2 ≤ s ≤ L/2, qn(s) = Pcp/L + 12 Pcp e s/L³ e qt = Vcp/L. A integração recupera Pcp, Vcp e o momento Pcp e. O máximo nas extremidades é qSd = √([Pcp (1 + 6 |e|/L)]² + Vcp²)/L. Avaliam-se a garganta e as faces de fusão em N/mm, com d* = mín(d, L/4), sem aumento direcional. A distribuição elástica é uma hipótese do modelo. A referência ao controle por comprimento é a Tabela 9, nota d, da ABNT NBR 8800:2024, com Errata 1 de 2025. As verificações da alma do par continuam em kN.

A ausência de sobreposição com a mesa do pilar deixa o caso fora do domínio. Se a sobreposição for parcial, confira o caminho de carga transversal. Com x além de (bfₚ − twᵥ)/2, a rotina marca uma pendência específica. Nenhuma resistência adicional da mesa é presumida. A sugestão procura larguras de 5 em 5 mm, da maior para a menor, e espessuras comerciais compatíveis com os mínimos, o alinhamento, a projeção da força e a esbeltez de compressão. Ela não otimiza a resistência. Se a série não oferecer solução, permanece a entrada manual.

## Painel com força mínima

Para 0 < √(N² + V²) < 45 kN, mantém-se a combinação original e adiciona-se a verificação de 6.1.5.2. Multiplicam-se N e V pelo mesmo fator, preservando o momento. Em momento puro não há direção de força a ampliar.

Na combinação real, V₀ = Vv + Fd,₀. Para acréscimos ΔP e ΔT nas componentes normal e tangencial, avaliam-se os dois limites da repartição da reação entre os trechos da viga.

- Mantendo o corte à direita, o painel recebe V₀ + ΔP/2.
- Mantendo o corte à esquerda, recebe V₀ − ΔP/2.

Adota-se o maior módulo com Nv,₀ + |ΔT|. Os dois extremos envolvem qualquer repartição do incremento de 0% a 100%. A repartição e a combinação conservadora com o axial são hipóteses da rotina. O item 6.1.5.2 fixa a força mínima.

## Apoio e flambagem lateral da alma

- Para 5.7.8, indique se existe restrição ao giro longitudinal no apoio ou se a alma está ligada a outra viga ou pilar. Na ausência de ambas as condições, são necessários enrijecedores de altura total ligados à alma e às duas mesas. O projeto deve demonstrar a contenção efetiva no apoio conforme 6.1.7.
- Para 5.7.5, confirme a contenção relativa das mesas no nó ou informe o maior trecho destravado de ambas que contém o nó. Lb igual a zero significa dado ausente. Se a rotação da mesa carregada é incerta, avaliam-se os dois ramos aplicáveis. Na rotação livre, os pares não dispensam o controle. Na impedida, com pares aplicáveis, o par e sua faixa de alma entram como verificação ativa e a resistência da alma isolada fica no comparativo, sem troca automática ao ultrapassar 100%.
- A condição |Mv| < Mr da viga deve abranger todas as combinações. Mudanças dos esforços, geometria, materiais e restrições invalidam a confirmação. Até nova confirmação usa-se Cr = 16E. Com uma extremidade próxima, a troca de seção ou inclinação pede nova conferência das faixas. Para viga contínua mantenha as duas linhas internas.
- As barras, a rigidez do nó, o sistema global de travamento, as ações fora do plano, a fadiga e a execução dos cordões ficam a cargo do projeto. A concordância entre cálculos analíticos não certifica o comportamento experimental da junta.

## Reprodução

Execute `python -m pytest -q tests/test_joelho*.py tests/test_catalogue_borders.py test_catalogue_home.py` na raiz do repositório. Os testes abrangem o equilíbrio do painel, fluxo excêntrico, verificação do apoio, trocas de perfil, leitura de arquivos, catálogos, formulário e memórias. A [R02](TOPO_W_HP_R02.md) registra as referências anteriores por componente. Na R03, o controle das soldas de mesa substitui o uso da resultante média. Para o método elástico de grupos de solda, consulte também [Eriksson Weld](https://erikssonsoftware.atlassian.net/wiki/spaces/EWLD/pages/3806658595/Elastic+Vector+Method).
