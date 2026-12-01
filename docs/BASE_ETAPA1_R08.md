# Recuperação dos esforços na placa de base enrijecida

Ensaio sintético com placa de 180 × 140 × 25 mm, compressão de 40 kN, momento de 3 kN·m e cortante de 2 kN. As unidades dos momentos de placa são N·mm/mm. O critério numérico do projeto é 5% por grandeza em cada lado da seção. A variação entre duas leituras é o módulo da diferença dividido pelo maior módulo das duas. A etapa 1 continua em verificação.

## Influência do modelo que fornece o contorno

A geometria, as equações de compatibilidade, os contatos e os graus de liberdade do recorte são os mesmos em cada par. Somente os deslocamentos impostos passam a vir de outra solução global. A transferência usa as funções C3D10 do mesmo sólido. Nas superfícies cilíndricas do A4, a comparação respeita o azimute e a altura em cada superfície de contato. As assinaturas no JSON permitem conferir as correspondências dos arquivos de entrada e de saída. A assinatura de comparação normaliza o título histórico, o comando do solucionador linear e o valor de cada deslocamento prescrito. Os nós e os graus de liberdade prescritos entram na assinatura.

| Janela 10, junto à nervura positiva | Margem do recorte | Contorno B | Contorno C | Variação do torsor |
|---|---:|---:|---:|---:|
| Malha original do recorte (H0) | 5 mm | 142,98 | 146,30 | 2,27% |
| Primeira subdivisão (H1) | 5 mm | 180,47 | 183,98 | 1,91% |
| H0 | 8 mm | 145,93 | 146,31 | 0,26% |
| H1 | 8 mm | 187,83 | 188,35 | 0,28% |

A janela 10 é o corte em y = 6,25 mm entre x = 40 e 90 mm. Com margem de 5 mm e H0, a troca B/C produz variação máxima de 0,89% no fletor das onze janelas. Dez torsores atendem a 5% nessa troca. A janela 5, em x = 40 mm entre y = 30 e 70 mm, é a exceção. Nela, H1 produz −0,057 e +2,220 N·mm/mm. A pequena diferença absoluta acompanha uma mudança de sinal. O critério relativo foi mantido. Nas seis janelas reavaliadas em H1, a variação do torsor nas outras cinco ficou entre 0,05% e 3,27%.

Na janela 10, a diferença quadrática média das trações local/global na parte interior do contorno da placa foi de 2,94% para B e 2,15% para C em H1 com margem de 5 mm. Com margem de 8 mm, os valores foram de 4,80% e 2,97%. A amostragem pondera por área os centroides das faces artificiais internas e usa as normais do elemento quadrático. Exclui faces originais e regiões próximas das bordas. O erro quadrático do perfil caracteriza esse contorno. O critério seccional continua aplicado individualmente ao fletor e ao torsor. [Ansys Mechanical APDL, seção 7.2.5](https://ansyshelp.ansys.com/public/Views/Secured/corp/v252/en/ans_adv/Hlp_G_ADV4_2.html).

## Localização da variação na placa

| Janela 10 com contorno C e margem de 5 mm | Fletor | Torsor | Contribuição do milímetro superior para o torsor |
|---|---:|---:|---:|
| H0 | −926,12 | 146,30 | 85,13 |
| H1 | −916,78 | 183,98 | 122,21 |
| Segundo refinamento focalizado (F2) | −909,14 | 213,78 | 150,64 |

O F2 concluiu a carga integral com 327.816 nós e 224.432 tetraedros quadráticos. Do H1 ao F2, a diferença do torsor é de 29,80 N·mm/mm (13,94%). O milímetro em contato com a raiz responde por 28,43 N·mm/mm dessa diferença. A decomposição preserva a seção física e o braço em relação ao plano médio. A soma das seis camadas recupera a integração completa em cada lado.

### Concentração de elementos na raiz

Em um segundo ensaio, concentrei os nós já existentes num raio de 2 mm em torno da raiz, na parte reta da nervura. Mantive a mesma geometria das superfícies de contato, volumes de material, posição do contorno artificial e equações de compatibilidade. A maior movimentação de nó foi 0,2074 mm. O determinante jacobiano permaneceu positivo em todos os elementos afetados. Na malha H1 com essa distribuição, o torsor vale 198,53 N·mm/mm. Na F2 com a mesma distribuição, vale 233,47 N·mm/mm. A diferença de 14,96% confirma a sensibilidade ao refinamento nessa região.

### Conferência por equilíbrio

Para cada componente horizontal, foi integrado o equilíbrio ponderado na espessura, sem força de volume,

$$\int_{\partial V}(z-t/2)\,t_i\,dA=\int_V\sigma_{iz}\,dV.$$

O controle inclui o corte vertical na extremidade interna da faixa, o extremo livre e as ações nas faces superior e inferior. Do lado do assento, o contato é sem atrito. No volume até o plano de simetria, a tração tangencial nesse plano é nula. Do lado do filete, o balanço usa a tração tangencial transmitida pela solda. No corpo da nervura inteira, a força pode ainda ser recuperada pela ação na mesa e pela reação de simetria. Os resultados completos identificam a alternativa usada e a orientação das componentes.

Na janela 10 e no modelo global C, o volume entre a seção e o plano de simetria fornece 329,10 N·mm/mm de torsor. Os modelos A e B fornecem 337,32 e 340,74. Um controle com 1 mm de profundidade, aplicado ao próprio recorte F2, fornece 298,94 do lado do assento e 224,53 do lado soldado. O valor integrado diretamente no mesmo recorte é 213,78. A dispersão entre essas recuperações impede atribuir um único torsor validado à faixa.

Também isolei a porção externa da nervura por cortes a 1, 2, 4, 6 e 8 mm da face da mesa. A esta ação foi acrescentada a contribuição do trecho interno do filete para recompor a mesma seção de placa. Na C, a janela 10 fornece 331,92, 327,02, 320,70, 293,38 e 312,75 N·mm/mm, respectivamente. Na janela 9, os resultados são 57,95, 55,79, 53,55, 44,32 e 52,78 N·mm/mm, ante 53,71 pelo lado do assento. O corte a 6 mm coincide com o término da perna do filete vertical. Todos os cinco cortes entram no registro.

## Chumbador A4

A comparação usa a mesma seção junto à face inferior da placa. O equilíbrio considera as forças de contato e reduz os momentos ao eixo deslocado da haste. No recorte de raio 17 mm, margem vertical de 14 mm, H1 e contorno B, a flexão integrada vale 9,963 kN·mm e a flexão por equilíbrio vale 9,538 kN·mm, diferença de 4,27%. A cortante integrada vale 2,149 kN e a de equilíbrio, 2,225 kN. A força axial integrada é de 88,45 N e a de equilíbrio é de 43,35 N. Com contorno C e o mesmo recorte, a axial é de 85,52 e 40,51 N, respectivamente. A flexão e a cortante próximas em módulo ainda deixam a componente axial pendente pelo critério individual.

## Reprodução

Os comandos partem de soluções globais concluídas. B e C identificam as malhas do ensaio R06. Os valores de penalidade, as propriedades elásticas, os contatos e o executável devem corresponder aos registros.

```sh
python -m tools.base_cfe.section_patch C faixa_B --boundary-parent B --window 10 --radius 5 --height 5 --level 1 --executable /caminho/ccx
python -m tools.base_cfe.section_patch C faixa_F2 --window 10 --radius 5 --height 5 --level 2 --focused --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.section_patch C faixa_graduada --window 10 --radius 5 --height 5 --level 2 --focused --root-grading 0.70 --linear-solver 'ITERATIVE CHOLESKY' --executable /caminho/ccx
python -m tools.base_cfe.cut_boundary_profile faixa_B B --output contorno.json
python -m tools.base_cfe.plate_layers faixa_F2 --output camadas.json
python -m tools.base_cfe.strip_balance faixa_F2 --depth 1 --output equilibrio_local.json
python -m tools.base_cfe.strip_balance C --global-window 10 --depth 6.25 --output equilibrio_assento.json
python -m tools.base_cfe.strip_balance C --global-window 10 --depth 6 --output equilibrio_filete.json
```

[Resultados numéricos por janela, contorno, lado e corpo livre](BASE_CONTORNOS_R08.json).
