# W 250 × 44,8 • Mapas, memórias e recomendações • R20

No catálogo, abrir **Base W sem enrijecedores · flexão biaxial** e selecionar **Modelo 3D · W 250 × 44,8 · R20**. A revisão mantém a moldura laranja. As verificações são locais e condicionadas. Os [limites de aplicação da R19](BASE_W250_R19.md) continuam em vigor. O campo estático de solda conserva a identificação R19 no JSON para indicar a versão do cálculo. A revisão do aplicativo consta no campo revisao.

## Como testar

1. Selecionar Bt44_5 e, na barra lateral, Estudo • 800 × 950 mm. Manter a altura de 900 mm e fck de 25 MPa.
2. Comparar o índice de solda por comprimento de 1,135 com o índice estático condicional de 0,630. O modelo elástico precisa de justificativa da redistribuição para este caso.
3. Ver o índice de von Mises de 0,378 na chapa. A escala das cores se ajusta aos valores de cada caso. Abertura é o afastamento vertical da face inferior em relação ao apoio rígido. Não representa pressão de contato ou flecha de serviço.
4. Abrir Cones e Subconjunto. A área comum entra uma vez e a hachura externa indica a parcela perdida na borda. O subconjunto tem projeção e resultante próprias. A envoltória de ancoragem inclui as demais verificações e a interação.
5. Alterar o fuste para observar o efeito sobre a ancoragem. O MEF da chapa mantém o apoio unilateral rígido. Os novos limites geométricos não mudam as reações.
6. Baixar a memória completa ou resumida no final da tela. O gráfico de soldas exportado usa o cordão de maior Uq elástico. A escolha feita na aba Soldas serve para inspeção local.

## Procedência dos mapas

Dos 73 casos com transferência integral pelas soldas, 22 têm campos da chapa pré-calculados em seis arquivos ZIP independentes (campos.zip e campos_*.zip). O pacote local com um único campos.zip também é compatível. Os restantes preservam os esforços e os pontos de controle. O botão de recálculo gera a imagem com o mesmo solver, se houver memória e convergência. A verificação interna compara dados de entrada, geometria, valor máximo e coordenadas. Um campo ausente ou incompatível não é interpolado. Novas análises registram as seis camadas, a malha em planta, os índices por célula e as aberturas dos nós inferiores.

Cada quadrilátero da planta reúne seis hexaedros pela espessura. O mapa de utilização toma o maior índice de von Mises nas duas fibras linearizadas e nas quatro linhas de integração. O mapa de afastamento toma o maior dos quatro valores nodais de abertura. As soldas são representadas por estações tributárias. As áreas de cone são projeções de cálculo. Não são superfícies físicas de fratura.

## Uso e segurança

O programa admite como hipóteses editáveis igualdade numérica f′c = fck e graute com resistência de 2 fck. Confirmar as especificações. A Tabela 18 orienta detalhes de referência do tipo 1 com A36. As dimensões que diferem das hastes Gr. 55 são mostradas sem alterar o cálculo. O usuário define o embutimento até a face de apoio da porca, distinto do comprimento h₁. A armadura geral não recebe crédito na resistência do cone.

A redistribuição permanece uma verificação complementar condicionada. A análise separa o índice por comprimento e o máximo na garganta. Verificar compatibilidade, ductilidade, metal-base, execução do corte, arruelas e pressão de apoio. A análise não comprova rigidez global do engaste, fuste ou fundação.
