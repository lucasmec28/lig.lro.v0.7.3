# Furo ajustado somente no modelo elástico

## Decisão e implementação

Em 30/11/2026, o usuário autorizou: “Pode ajustar o furo à haste apenas no
modelo elástico, mantendo o furo real no desenho e nas verificações”.
Essa decisão está resolvida e substitui a pendência registrada em
`BASE_CONTATO_ATUAL_20261130.md`.

Na rota de cisalhamento pelos chumbadores, o furo da malha acompanha o
diâmetro da haste efetivamente modelada. No adaptador atual, a haste usa
diâmetro de passo. No caso sintético: nominal 19,05 mm, haste modelada
17 mm, furo elástico 17 mm e furo físico 22 mm. Esses números são dados
de diagnóstico, não dimensões padronizadas adotadas para um projeto.

O contato haste–furo possui superfícies geometricamente coincidentes e nós
independentes. Transmite pressão normal, permite abertura e não recebe
atrito, solda ou vínculo rígido. Foi retirado o deslocamento virtual
`*CLEARANCE` que provocou pressões artificiais na tentativa anterior.
O solver rejeita arquivos antigos da montagem que ainda usem esse recurso.

`LocalBase`, o JSON original e `Assembly.plate_hole` mantêm o furo físico.
`plate_net_plan_area` continua descontando esse furo real. A geometria
idealizada aparece somente em `elastic_hole_geometry` e
`elastic_plate_net_plan_area`, com registro da autorização e da alteração
de rigidez local. A função de detalhamento recebe o furo físico. Na opção
pela barra, a malha mantém o furo físico e não ativa contato haste–furo.

## Verificação executada

Os casos pertencem ao mesmo diagnóstico sintético anterior: placa
180 × 140 × 25 mm, W de 80 × 60 mm, quatro chumbadores, seis nervuras,
porcas inferiores equivalentes D=30 mm/h=12 mm, grout de 30 mm a 45°.
N=40 kN de compressão, M=±3 kN·m e V=±2 kN. Materiais, bloco, apoios
e cargas não foram modificados para obter convergência. A rigidez numérica
de contato foi mantida em 10⁶ N/mm³, sem alterar módulos dos materiais.

| Caso | Fator de malha | Nós | Elementos | Tempo do solver | Erro normalizado de equilíbrio |
|---|---:|---:|---:|---:|---:|
| N/M/V | 3 | 30.015 | 15.466 | 167,0 s | 4,36 × 10⁻⁸ |
| N/M/V refinado | 2 | 35.540 | 18.568 | 240,5 s | 1,21 × 10⁻⁷ |
| N/M/V refinado novamente | 1 | 64.951 | 35.004 | 577,7 s | 4,19 × 10⁻⁸ |
| N/−M/−V | 3 | 30.027 | 15.475 | 204,4 s | 2,75 × 10⁻⁸ |

Essas quatro execuções concluíram e passaram na recuperação independente das
forças a partir das tensões de integração. A pressão nodal média máxima
de contato foi 105,523 / 99,293 / 109,028 / 104,681 MPa, respectivamente. Esses valores
não constituem verificação resistente nem limite garantido de pressão
pontual. A penetração nodal ficou próxima de 0,0001 mm.

Entre os fatores 3 e 2, a máxima diferença dos componentes de momento da
placa na grade física de 36 pontos foi 11,002%, normalizada pelo maior
componente no par comparado. Entre os fatores 2 e 1, foi 7,616%. Para os
esforços de membrana, foram 21,507% e 18,156%, respectivamente.
O comparador também informa diferenças absolutas e relativas por componente:
uma força axial grande não pode esconder falta de convergência de V ou M.

Na última comparação, as diferenças dos componentes de momento xx, xy e yy,
normalizadas separadamente, foram 6,945%, 27,722% e 10,518%. Portanto, o
indicador agregado de 7,616% não demonstra convergência de todos os componentes.
Nos chumbadores, componentes menores também continuam sensíveis à malha e à
quadratura. O JSON preserva as diferenças absolutas, percentuais por componente
e as duas ordens de integração dos cortes, sem converter percentuais baixos
dos componentes predominantes em aprovação automática.

Os momentos da placa usados na comparação foram integrados adaptativamente
na espessura. Na malha de fator 1, a diferença entre integração de 32 pontos
e adaptativa foi 0,963% pelo indicador agregado; a estimativa máxima de erro
da integração adaptativa escalada foi 1,64 × 10⁻⁵ N/mm. Essa estimativa de
quadratura não mede o erro da malha. A reconstrução de tensões a partir dos
deslocamentos, comparada às tensões de integração impressas independentemente,
teve diferença relativa máxima de 0,057% na amostra da placa dessa malha.
A inversão de M/V foi resolvida em malha gerada separadamente; não constitui
um ensaio de simetria ponto a ponto com malhas idênticas.

Uma tentativa adicional com todas as ações nulas não concluiu dentro de
120 s. Nenhum resultado parcial desse caso foi aceito. Isso fica registrado
como limitação do diagnóstico de carga nula, sem substituir o resultado
pelas saídas parciais. Para evitar repetição dispendiosa desse caso sem ações,
o adaptador agora o identifica antes de chamar o executável, informa que
não há carregamento para analisar e não gera resultado de dimensionamento.

Passaram **70 testes de software**, que preservam furo físico, área líquida, função de desenho,
dimensões da haste, separação dos corpos e ausência de atrito. A malha da
opção por barra também é conferida com seu furo real. A convergência local
e a validação completa da base continuam separadas dessa correção geométrica.

Os dados, ações de cada execução, hashes, resultados amostrados e comparações
estão em `BASE_FURO_ELASTICO_DIAGNOSTICS_20261130.json`. A correção geométrica
está concluída; permanecem a qualificação dos esforços locais e a integração
resistente. Não foi adotada tolerância de aceitação por inferência.

## Reproduzir

```bash
python -m tools.base_cfe.current --case nmv --shear-path anchor_bearing \
  --mesh-factor 3 --contact-method penalty --normal-penalty 1000000 \
  --executable /caminho/ccx_2.24 --output-dir /tmp/base_ajustada --timeout 360
python -m tools.base_cfe.inspect_current --directory /tmp/base_ajustada \
  --sampling docs/BASE_CFE_CURRENT_SAMPLING_20261130.json
```

`--library-dir` pode indicar as bibliotecas do executável. A grade de
amostragem acima é exclusiva do caso sintético. O ajuste não transforma
os exemplos em dados de projeto, nem libera dimensionamento automaticamente.
O pacote Streamlit publicado não foi alterado; não é necessário reboot.
