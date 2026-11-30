# Placa de base com porcas de nivelamento · esforços locais

Revisão de 30/11/2026. Diagnóstico sintético do caminho de cortante pelos chumbadores com o furo ajustado à haste somente na malha elástica. Placa de 180 × 140 × 25 mm, seis nervuras, quatro chumbadores, N = 40 kN de compressão, M = 3 kN·m e V = 2 kN. Eixos, materiais, apoio, graute a 45°, contato das porcas, simetria em y e rigidez normal de contato de 10⁶ N/mm³ seguem a revisão anterior. Os valores de interface são do meio modelo.

## Placa

| Fator de malha | Nós | Pico do módulo do momento principal nos 36 pontos originais (N·mm/mm) | Pico nos 39 pontos adicionais (N·mm/mm) | Posição do pico adicional (mm) |
|---|---:|---:|---:|---|
| 2 | 35.540 | 1.975 | 2.032 | (36,25; 15) |
| 1 | 64.951 | 2.003 | 2.778 | (40; 20) |
| 0,8 | 102.348 | 2.578 | 2.578 | (40; 15) |

O refinamento até 56.720 elementos C3D10 concluiu com erro normalizado de equilíbrio de 1,42 × 10⁻⁸. Entre as malhas 1 e 0,8, as maiores diferenças nos componentes Mxx, Mxy e Myy foram 22,16%, 20,26% e 14,42%, cada uma normalizada pelo maior módulo do próprio componente no par. O índice agregado dos esforços de membrana foi 25,49%. As ações são as mesmas nos três modelos.

A diferença de 28,7% entre 2.003 e 2.578 usa como denominador o valor da malha anterior. As diferenças de componentes acima usam o maior valor do par. A grade complementar concentra pontos perto da face da mesa e da região onde o Mxy tinha variado. A mudança de posição do máximo mostra por que comparar somente duas envoltórias pode esconder a variação local. As duas grades fornecem máximos amostrados.

## Caminho das forças

Foi solicitada a integração de força e momento em cada um dos 13 pares de contato, pela saída CF de *CONTACT PRINT do CalculiX 2.24 (§7.23). A malha original de fator 3 e a de fator 1 foram recalculadas com as mesmas cargas e geometria, acrescentando essa saída. Sinais abaixo indicam a ação sobre a placa na malha de fator 1.

| Interface | Componente | Ação no meio modelo |
|---|---|---:|
| Graute sob a placa | Vertical | +18,482 kN |
| Porca inferior A4 | Vertical | +5,363 kN |
| Porca inferior A2 | Vertical | 0,000 kN |
| Arruelas superiores A2 e A4 | Vertical | −3,781 e −0,064 kN |
| Contato lateral haste–furo A2 e A4 | Horizontal x | +0,617 e −1,616 kN |

O somatório de todos os pares com a carga externa do meio modelo deixa resíduos de −0,00039 N em Fx e +0,00498 N em Fz. O momento residual em My vale 10,93 N·mm usando a carga na geometria nominal e 14.627 N·mm aplicando as mesmas forças nas posições deslocadas dos nós (cerca de 0,98% do momento aplicado nominal). A segunda comparação explicita a diferença de configuração na análise de pequenos deslocamentos. A reação na ponta do chumbador e as parcelas de atrito permanecem distintas dos esforços internos da haste.

## Chumbadores

A integração cobre a seção real da malha quadrática, com três ordens radiais (12, 24 e 48) e duas orientações da quadratura de maior ordem. A geometria curva vem dos dez nós de cada elemento. O método foi verificado em seção poligonal com campo quadrático de deslocamentos e em contorno curvo com área calculada independentemente. A referência local no trecho livre dentro da arruela superior é o equilíbrio do conjunto porca–arruela–haste acima do corte. As forças equivalentes da face da arruela são recuperadas das tensões de Gauss impressas pelo solver.

Na malha de fator 0,8, a força vertical na arruela A2 foi 3.781,89 N. As integrações da haste a z = 27 e 31 mm deram 3.772,75 e 3.800,21 N, respectivamente. O momento Mx no segundo corte foi −176,62 N·mm para uma referência de −274,69 N·mm. O documento JSON registra todas as componentes, com sinal, inclusive nos cortes internos da placa a z = 6,25 e 18,75 mm, onde há contato lateral distribuído e o equilíbrio isolado da arruela não se aplica.

O equilíbrio global e o caminho de carga foram confirmados neste diagnóstico. A distribuição de flexão perto da mesa e alguns momentos locais da haste ainda variam. O uso no dimensionamento requer estabelecer seções físicas de verificação da placa e das soldas e confrontar os esforços governantes dessas seções com uma referência independente. O módulo publicado continua usando seus métodos disponíveis.

## Reprodução

Usar o comando da revisão BASE_FURO_ELASTICO_20261130.md com fator 0,8. Executar os comandos abaixo no mesmo ambiente do solver e do pós-processamento. Para a saída por par, gerar o arquivo de cálculo com a presente versão e executar o CalculiX novamente.

~~~
python -m tools.base_cfe.inspect_current --directory CASO --sampling docs/BASE_CFE_CURRENT_SAMPLING_20261130.json
python -m tools.base_cfe.inspect_current --directory CASO --sampling docs/BASE_CFE_STATIONS_R02.json --output estacoes_adicionais.json
python -m tools.base_cfe.compare_current --first CASO_1 --second CASO_08 --study mesh --output comparacao.json
python -m tools.base_cfe.washer_balance --directory CASO --sampling docs/BASE_CFE_CURRENT_SAMPLING_20261130.json --output chumbadores.json
python -m tools.base_cfe.contact_actions --directory CASO_COM_CF --output contatos.json
~~~

As saídas numéricas, os hashes dos arquivos do solver e as coordenadas dos pontos estão em BASE_CONTATO_ESFORCOS_R02.json. Os registros identificam as propriedades e as cargas do diagnóstico pelo manifesto e pelo arquivo de entrada de cada execução.
