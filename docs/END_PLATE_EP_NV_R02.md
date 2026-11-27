# End plate EP-NV-R02 — pernas independentes

Correção de interface e propagação geométrica sobre EP-NV-R01, em 27/11/2026.
O modelo nominal V/N e seus limites permanecem os documentados em
END_PLATE_EP_NV_R01.md.

## Entradas e compatibilidade

O painel “Soldas e montagem” abre expandido e possui dois campos:

- Filete da alma (mm): dois cordões, um em cada face da alma.
- Filete das mesas (mm): cordões internos e externos das duas mesas.

Os limites de detalhamento mostrados abaixo de cada campo usam a espessura
da junta correspondente e a declaração de reforço. A resistência é calculada
separadamente. Os campos não corrigem nem limitam silenciosamente as entradas.

No JSON, `weld` passa a identificar o filete da alma quando existe
`flange_weld`. Arquivos legados sem `flange_weld` conservam a interpretação
anterior: a perna única vale para ambas as juntas. Ao editar no app, os dois
valores são exportados explicitamente. A end plate engastada conserva sua
serialização, seu modelo CJP e seus resultados.

## Propagação no cálculo

- A perna da alma define garganta e comprimento útil dos filetes da alma,
  os caminhos correspondentes no metal-base e a folga horizontal à ferramenta.
- A perna das mesas define garganta e comprimentos úteis dos filetes internos
  e externos das mesas, seus caminhos no metal-base, folgas verticais e sobra
  superior/inferior necessária.
- O desconto de extremidades é 2w, com o w de cada junta. O critério de
  filetes contínuos curtos conserva wcalc=min(w; L/4).
- Desenho, equações, propriedades e ambas as versões Word mostram as duas
  pernas. O Word resumido conserva exatamente duas tabelas.
- Alterar qualquer perna invalida a memória anteriormente gerada.

## Diagnóstico do caso de regressão

VS 200 × 26 tem alma de 4,75 mm e mesas de 9,50 mm. Uma perna única de 6 mm
não satisfaz o limite de borda adotado para a alma, embora satisfaça o das
mesas. Não foi detectada colisão nesse caso com g=80 mm, bp=140 mm, duas linhas
de parafusos de 19,05 mm e passo de 120 mm.

A NBR 8800:2024 corrigida 2025 fornecida, 6.2.6.2.1/Tabela 11 e 6.2.6.2.2,
pp. impressas 80–81 (PDF 102–103), estabelece o mínimo por menor espessura e
o máximo ao longo da borda. Para t<6,3 mm, a declaração de reforço não amplia
o limite t do item (a). Portanto, os limites de detalhamento da alma desse
caso são 3 a 4,75 mm. O teste com alma de 4 mm e mesas de 6 mm atende às
verificações calculadas, com índice governante 0,427521; esse teste não muda
automaticamente as entradas do usuário.

O aviso para g fora de 90–140 mm permanece uma recomendação complementar
SCI de flexibilidade. Não afirma interferência, nem reprova sozinho o
resultado do modelo nominal. Os controles de espaçamento, bordas e montagem
permanecem independentes e ativos. Falhas reais de detalhamento continuam
visíveis, com o nome do campo a editar.

## Verificação

Os testes cobrem importação do campo legado, independência das resistências,
comprimentos/gargantas analíticos, folgas em cada direção, pernas inválidas,
Word/SVG, persistência das duas entradas após voltar ao catálogo e
invalidação de exportação antiga. Há comparação dos cinco presets de momento
com a revisão publicada anterior.

```sh
python -m pytest -q tests/test_end_plate_prying.py tests/test_end_plate_nv.py tests/test_end_plate_split_weld.py
python -m pytest -q tests/test_end_plate_ui.py test_catalogue_home.py
```

Implantação: executar `python build_w_gusset_overlay.py` e publicar app.py,
dg39_candidate.zip e requirements.txt juntos. O pacote base não foi alterado.
