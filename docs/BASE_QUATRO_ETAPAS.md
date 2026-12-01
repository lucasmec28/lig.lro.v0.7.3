# Placa de base engastada W · acompanhamento em quatro etapas

## Situação em 01/12/2026

| Etapa | Situação | Evidência e condição de conclusão |
|---|---|---|
| 1. Esforços na placa e no chumbador | Em verificação | R06 terminou com oito gargantas estáveis e 15 de 22 momentos da placa dentro de 5% no último refinamento. A conferência independente do A4 e o refinamento localizado estão descritos abaixo. |
| 2. Detalhamento construtivo | Definido para desenvolvimento | Quatro juntas laterais de topo de penetração total quando a família de nervuras de mesa está ativa. Demais juntas em T com dois filetes contínuos de perna informada. A tela e as memórias usam as dimensões ativas da arruela e dos cordões. O exemplo de montagem tem 7,75 mm de folga. |
| 3. Dimensionamento do conjunto | Em desenvolvimento | Há esforços nas seções de penetração total e por unidade de comprimento. A aprovação depende de esforços validados, da resistência dos componentes e da faixa de configurações coberta. |
| 4. Integração e publicação | Em desenvolvimento | A tela e ambas as memórias mostram o mesmo índice de referência calculado. O adaptador lê geometria e montagem de projeto. A publicação da ligação enrijecida depende das etapas resistentes. |

### 1 · Placa e A4

O critério de 5% é o adotado para a verificação numérica do projeto. São preservadas as coordenadas físicas dos cortes e as duas leituras de cada seção. O novo controle de tamanho local atua no primeiro milímetro sob as raízes, nas bordas das mesas e na haste, no nível da face inferior da placa. O campo de malha dos filetes e a geometria de referência permanecem os da malha C.

O equilíbrio do corpo superior do A4 usa os contatos da arruela superior e da haste no furo. O corpo inferior usa os contatos restantes e a reação da extremidade enterrada, recuperada separadamente das tensões de Gauss da haste. Os momentos são reduzidos ao mesmo eixo deslocado. A integração direta das tensões é feita a 0,0001 mm acima da face da placa, em três quadraturas.

| Malha R06 | Momento fletor pelo corpo superior (N·mm) | Pelo corpo inferior (N·mm) | Pela tensão na seção (N·mm, faixa das três quadraturas) |
|---|---:|---:|---:|
| A | 10.007,8 | 10.010,2 | 10.784,5 a 10.801,5 |
| B | 10.013,2 | 10.015,4 | 10.748,5 a 10.786,2 |
| C | 9.997,4 | 9.999,9 | 10.827,5 a 10.847,9 |

Na C, os módulos obtidos por equilíbrio diferem 0,026%. O maior resíduo de componente de momento é 3,84 N·mm. A quadratura varia menos de 0,2% no módulo da flexão. A diferença da ordem de 8% com a tensão local persiste. Ver [forças e momentos com sinal](BASE_A4_R07.json) e [R06](BASE_FILETES_GLOBAIS_R06.md).

### 2 · Juntas e montagem

A decisão de projeto é penetração total na ligação coplanar de cada nervura lateral com a mesa. A seção geométrica comum tem altura da nervura e espessura igual à menor das duas peças centradas. Cada lado da junta fornece uma leitura da mesma seção. A perna escolhida pelo usuário dimensiona geometricamente os filetes das juntas em T. A escolha de penetração total não define ângulo de chanfro, cobre-junta ou procedimento de execução.

O exemplo usa placa de 200 × 140 × 25 mm, quatro arruelas superiores de 40 × 40 × 8 mm e eixos em x = ±75 mm, y = ±40 mm. A folga mínima até o contorno da nervura com os filetes de 6 mm é 7,75 mm. Até as bordas da placa as folgas são 5 mm em x e 10 mm em y. A montagem foi malhada por inteiro com 193.901 nós, 115.603 elementos e 33 pares de contato. É um ensaio de geometria, distinto das malhas de comparação resistente da R06. Folgas de montagem e tolerâncias de fabricação são próprias de cada projeto. O aplicativo sinaliza sobreposição e permite ajustar as dimensões.

### 3 · Esforços nas juntas de penetração total

O ensaio R06 tem área geométrica de 400 mm² por junta, com 40 mm de altura e 10 mm de espessura comum. Foram integradas as trações dos elementos da mesa e da nervura com a mesma normal +y. As faixas físicas de 1 mm de altura recompõem as forças e os momentos do corte inteiro. Na NM4 da malha C, o último milímetro superior apresenta força normal de −1.183,8 N/mm pelo lado da nervura e −602,1 N/mm pelo lado da mesa. Há uma diferença local de recuperação na extremidade que impede usar essas leituras para aprovar a junta. A Tabela 9, nota d, da ABNT NBR 8800:2024 orienta a verificação por comprimento efetivo unitário quando as tensões são não uniformes. A análise em faixas oferece um diagnóstico da distribuição. [Resultados por lado e por faixa](BASE_CJP_R07.json).

### 4 · Aplicativo e reprodução

Na presença das nervuras, o índice abaixo do desenho e nas memórias identifica o caráter de referência do cálculo da base sem contribuição delas. O maior valor e a verificação governante vêm da avaliação atual das entradas. A entrada por projeto do adaptador numérico usa o modelo completo e exige a montagem explícita. Para reproduzir o exemplo geométrico a partir da raiz do repositório:

```sh
python -m tools.base_cfe.current --project examples/base_W_CJP_montagem_R07.json \
  --mesh-factor 2 --joint-size 4 --fillet-size 2 --contact-method penalty \
  --normal-penalty 1000000 --output-dir montagem
```

Para uma saída global concluída da R06, as ferramentas `tools.base_cfe.anchor_free_body` e `tools.base_cfe.lateral_cjp` recebem o diretório da malha e `--output arquivo.json`.
