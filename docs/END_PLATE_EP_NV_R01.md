# End plate rotulada — EP-NV-R01

Revisão de 27/11/2026, sobre 0.9.73 + WWG-R01 + SP-R01.

## Critério declarado e limite do resultado

O responsável solicitou manter a chapa soldada à alma e às duas mesas,
verificando cisalhamento apenas na alma e em suas soldas, e tração pela
seção completa. A rotina aplica esse modelo nominal a esforços estáticos
de cálculo V e N, com N positivo em tração e negativo em compressão.

Não foi adotado o detalhe de chapa parcial soldada somente à alma encontrado
na referência de V/N. O exemplo complementar não qualifica automaticamente
o detalhe de altura total. As verificações abaixo são as verificações do
modelo nominal declarado, e não uma qualificação experimental da ligação.

A classificação como rótula na estrutura permanece a critério do responsável,
nos termos da NBR 8800, 6.1.2.3. Não se determina curva momento–rotação, rigidez
rotacional ou forças adicionais causadas pela rotação. A análise global da
viga e da coluna permanece externa ao módulo. Não há momento externo aplicado.

## Distribuição das ações

- A área A é a área do catálogo; Af=bf tf por mesa; Aw=A−2Af, conservando as concordâncias.
- Nf=N Af/A por mesa; Nw=N Aw/A. A soma Nw+2Nf é exatamente N.
- V integral nos dois filetes da alma; nenhuma parcela de V é atribuída às mesas.
- As soldas da alma resistem à resultante de V e Nw; as de cada mesa resistem a Nf.
- Tração nos parafusos por bandas tributárias delimitadas pelos pontos médios entre linhas. As linhas extremas recebem a área das mesas; a área da alma/concordâncias é distribuída entre as faces internas das mesas. A distribuição é nominal, simétrica e equilibrada.
- V é uniforme no grupo de parafusos. Rosca no plano de corte é a opção padrão existente.
- Em compressão, não se atribui tração aos parafusos nem resistência por atrito.

Sob compressão, o cálculo especifica faces da chapa e da mesa da coluna
usinadas e ajustadas para contato conforme 6.6.2. A área de contato resistente
é limitada à projeção da seção da viga. A condição deve ser satisfeita na
fabricação; não é uma constatação de uma junta existente. A extremidade da
viga transmite N à chapa pelas soldas verificadas, sem dispensá-las por contato.

## Verificações principais

As 18 verificações calculadas são agrupadas em nove linhas na saída resumida.
Cada grupo conserva a solicitação, resistência, unidade e referência de seu
componente governante; todos os componentes constam na versão completa.

| Grupo | Verificações |
|---|---|
| Parafusos | Interação elíptica de tração e cisalhamento, NBR 6.3.3.4 |
| Chapa e parafusos | Alavanca por linha, placa flexível, 6.3.5.2–6.3.5.4 |
| Mesa da coluna e parafusos | Alavanca por linha no receptor, 6.3.5.2–6.3.5.4 |
| Soldas da alma e metal-base | Resultante V/Nw, garganta e caminhos no metal-base |
| Soldas das mesas e metal-base | Nf em cada mesa, filetes internos e externo |
| Viga | Axial na área total; V na alma com Cv; interação elástica local de N/V |
| Contato nos furos | Contato e rasgamento na chapa e na mesa da coluna |
| Chapa | Cisalhamento bruto/líquido, blocos parciais e total, flexão de faixas e interação V/M |
| Apoio | Escoamento local da alma, enrugamento sob compressão e contato chapa–coluna |

O efeito alavanca usa a resistência à tração do parafuso disponível após
a interação com V. A espessura para alavanca nula é informativa; a placa
flexível pode atender pela NBR 6.3.5.4. Se o parafuso já é insuficiente antes
da alavanca, o cálculo registra a falha resistente sem criar valores infinitos.

Filetes: sem ganho direcional da resistência; comprimentos úteis conservadores
com desconto de 2w por segmento. Segmentos curtos usam wcalc=min(w; L/4),
conforme 6.2.6.2.3. Os filetes externos também ficam limitados à projeção
física da chapa. Os comprimentos físicos não são aumentados pelo programa.

Na chapa, as faixas sob V são verificadas pela formulação nominal de flexão
e estabilidade F11 do AISC 360-16, com Cb=1, sem crédito de contenção pelas
mesas. A resistência nominal é dividida por γa1 da NBR, sem misturar o
coeficiente americano φ. A interação V/M é complementar, Manual AISC,
Eq. 10-5. Isso é identificado na saída; não se apresenta essa equação como
um item da NBR. A ação axial fora do plano é tratada separadamente pelo
modelo de alavanca; não há solução de casca ou interação tridimensional.

Os limites usuais do SCI para flexibilidade (gabarito, espessura e aço da
chapa) são recomendações com aviso, sem interromper o cálculo nominal de
resistência. Sobreposições, medidas impossíveis, materiais inválidos e
falhas resistentes continuam identificados. Aviso não equivale a aprovação
da geometria ou da fabricação.

## Fontes e rastreabilidade

- ABNT NBR 8800:2024, versão corrigida 2025, PDF fornecido pelo usuário: 6.1.2.3 (p. impressa 69); soldas, 6.2.5–6.2.6; parafusos/alavanca, 6.3.3–6.3.5 (pp. 85–90); elementos de ligação, 6.5; contato usinado, 6.6.2 (p. 98).
- Critério de distribuição V/N solicitado pelo responsável em 27/11/2026. A distribuição por áreas e bandas é a idealização nominal explicitada acima.
- AISC 360-16, F11, complemento para as faixas da chapa: https://www.aisc.org/globalassets/aisc/publications/standards/a360-16-spec-and-commentary.pdf
- Exemplo complementar V/N de chapa parcial (geometria diferente): https://skyciv.com/docs/skyciv-connection-design/design-of-steel-connections-using-aisc-360-16/end-plate-shear-axial-connection-design-example/

## Uso e arquivos

Catálogo → End plate rotulada → NBR · V na alma e N na seção completa.
Informar uma combinação de cálculo por vez, em kgf: V vertical e N axial.
As verificações são atualizadas com as entradas. Selecionar “Memória
detalhada” para o desenvolvimento; desmarcar para as duas tabelas.
Alterar entradas invalida o Word anterior, que deve ser gerado novamente.

Os projetos JSON anteriores permanecem importáveis, preservando as entradas.
A conferência mínima de força da NBR 6.1.5.2 permanece explícita; não é uma
nova majoração dos esforços do Robot. Desativá-la mantém o modo de comparação
identificado, sem conclusão normativa.

Fontes em end_plate_overlay/lro/. Executar `python build_w_gusset_overlay.py`.
Publicar app.py, dg39_candidate.zip e requirements.txt juntos. O arquivo
codigo_lro.zip permanece com o mesmo hash e contém as demais ligações.

Testes em processos Python separados, pois cada grupo extrai o pacote:

```sh
python -m pytest -q tests/test_end_plate_prying.py tests/test_end_plate_nv.py
python -m pytest -q tests/test_end_plate_ui.py tests/test_single_plate_ui.py test_catalogue_home.py tests/test_w_gusset_ui.py
python -m pytest -q tests/test_single_plate_detailing.py
```

Incluem equilíbrio das áreas/forças, ambos os sinais de N, carga somente V,
carga somente N, parafusos insuficientes, W200, geometria inválida, JSON,
exportações Word e invalidação de relatório antigo. As verificações de
end plate engastada foram comparadas com a revisão anterior, sem alteração.
