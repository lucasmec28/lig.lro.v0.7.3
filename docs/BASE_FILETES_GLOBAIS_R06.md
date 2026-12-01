# Placa de base com filetes sólidos no modelo global

## Geometria do ensaio

A R06 aplica a carga no topo da coluna e resolve em conjunto a placa, o perfil, seis nervuras, os cordões em T, os quatro chumbadores com suas arruelas e porcas, o graute e o bloco. O caso sintético combina compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. A análise usa simetria no plano da alma. No semimodelo existem 19 pares de contato sem atrito. Seis permitem abertura ou compressão entre as nervuras e a peça receptora. Os demais representam as interfaces da R04. A rigidez normal de penalização vale 1.000.000 N/mm³. A geometria elástica do furo permanece ajustada à haste de 17 mm, com furo de detalhamento de 22 mm.

Cada junta em T tem dois filetes contínuos de pernas iguais de 6 mm no ensaio. Nas nervuras centrais, o filete horizontal e o vertical de cada lado formam um único sólido contínuo no canto. Cada seção nominal de garganta é integrada individualmente. Nas quatro nervuras laterais, o encontro coplanar com a mesa conserva a continuidade elástica da hipótese anterior. A preparação e a penetração dessa junta de topo continuam em aberto. A ligação da própria coluna à placa mantém a hipótese de continuidade da R04.

**Interferência com a arruela original.** No caso anterior, os centros dos chumbadores estão em x = ±65 mm e y = ±30 mm, e a arruela quadrada mede 40 mm de lado. No quadrante positivo, uma borda está em y = 10 mm e o pé do filete central alcança y = 12,25 mm. Outra borda está em x = 45 mm e o pé do filete lateral alcança x = 47,25 mm. Há sobreposição de 2,25 mm em ambas as direções. A montagem original é preservada. Para o ensaio R06 adota-se arruela quadrada de 35 mm, com a mesma espessura de 8 mm, mantendo chumbadores e porcas nas coordenadas originais. A folga geométrica mínima entre arruela e pé do cordão fica em 0,25 mm. A variante serve à análise de convergência. A folga de montagem e o dimensionamento da arruela para um projeto exigem verificação própria.

![Vista em planta do quadrante positivo da placa, com as duas arruelas e as regiões de sobreposição.](BASE_ARRUELA_E_FILETES_R06.png)

## Grandezas verificadas

A integração das tensões de cada tetraedro quadrático fornece o vetor de força na garganta. A tensão média resulta de seu módulo dividido pela área nominal integrada. São 212,13 mm² em cada cordão horizontal das nervuras centrais e 169,71 mm² nos demais cordões deste caso. O semimodelo contém oito seções independentes de garganta. Um campo de deslocamentos com tensão hidrostática uniforme de 50 MPa recuperou as áreas geométricas e 50 MPa em todas as oito seções das duas malhas.

Os cortes da placa mantêm as 11 posições da R04. Em cada uma são avaliados o momento fletor por unidade de largura e o momento torsor por unidade de largura, pelos dois lados do plano. Os cortes adicionais a 1 e 2 mm de cada lado da borda da nervura central e no pé do filete complementam a leitura. O critério numérico permanece em 5% para cada grandeza e cada limite do corte, usando 100 |b − a| / máx(|a|, |b|). Verificar a convergência da tensão média e verificar a resistência de cálculo da solda são etapas distintas.

## Andamento do estudo de malha

As malhas com alvos de 2,0 e 1,5 mm nos filetes usam, respectivamente, 126.187 e 149.683 nós. O tamanho de referência na zona da ligação permanece em 3,5 mm. A terceira malha preparada usa alvo de 1,2 mm e tem 185.596 nós. Os três modelos passam pelo controle de jacobiano positivo. A integração da placa e das gargantas é conferida também com as tensões dos quatro pontos de integração, além do campo de deslocamentos. Este registro inicial documenta a geometria e o procedimento, enquanto as soluções com contato estão em execução.

## Reprodução

Executar na raiz do repositório, com as dependências de desenvolvimento do adaptador e o CalculiX 2.24. Para a segunda malha, usar outro diretório e alterar apenas o alvo dos filetes para 1,5 mm. A opção de ensaio para a arruela atua apenas no caso sintético.

```sh
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing \
  --mesh-factor 1 --joint-size 3.5 --solid-fillet-leg 6 --fillet-size 2 \
  --washer-side 35 --contact-method penalty --normal-penalty 1000000 \
  --executable /caminho/ccx_2.24 --output-dir CASO_A --timeout 7200
python -m tools.base_cfe.global_weld_review CASO_A CASO_B --output resultados.json
```

[Submodelos e interface do app na R05](BASE_FILETES_R05.md) · [Modelo e cortes de referência na R04](BASE_REFINAMENTO_LOCAL_R04.md) · [Controles de tamanho local de malha no manual do Ansys](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/wb_msh/ds_Meshing_Sizing.html)
