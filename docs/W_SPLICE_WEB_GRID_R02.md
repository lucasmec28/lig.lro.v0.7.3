# Emenda W N/M/V — linhas da alma e exemplo W 200, R02

30/11/2026. Solicitação: permitir editar a quantidade de linhas de parafusos
da alma e criar um exemplo convencional a partir do JSON fornecido pelo
usuário. A revisão R01 mantinha a malha 2 × 3 fixa na interface e em partes
do cálculo. O pacote da branch main ainda usava a rota convencional anterior.

## Comportamento

- Na seção **3 · Talas da alma e parafusos**, campos **Posições longitudinais
  por ponta** e **Linhas na altura da alma**. Contagem física da alma:
  `2 × posições × níveis`, pois os mesmos parafusos atravessam as duas talas.
- Geometria, desenho, contagem, JSON e Word acompanham a entrada atual.
  Alterar uma quantidade invalida o Word anterior. Carregar um exemplo
  restaura seus campos, sem alterar automaticamente outros projetos.
- Seletor em **Exemplos e projeto JSON**, com botão **Carregar exemplo**.
- Conforme resposta expressa do usuário nesta etapa, N/M/V são informados
  pelo usuário do app. A recomendação de resistência do membro não exige
  nova declaração para calcular. Importações antigas com política pendente
  recebem aviso explícito da migração. Combinação adicional informada e
  conferência normativa separada de 45 kN permanecem; ações originais
  nunca são sobrescritas.

## Cálculo e domínio

Distribuição elástica do grupo pelas coordenadas de todos os parafusos,
centroide real e `J = soma(x²+y²)`. A parcela direta é `V/n`, sem os antigos
valores fixos de seis parafusos, doze parafusos totais de alma e três furos
deduzidos da seção do membro. Conservadas as equações resistentes anteriores.

Referência do modelo elástico: Kulak, Fisher e Struik, *Guide to Design
Criteria for Bolted and Riveted Joints*, 2ª edição, seção 13.3, pp.220–221:
https://www.boltcouncil.org/files/2ndEditionGuide.pdf
Não se adotou redução empírica da excentricidade. Resistências e detalhamento
continuam vinculados à NBR 8800:2024, versão corrigida 2025, já implementada.

Os caminhos de bloco L/U das bordas reais são enumerados para a malha atual.
Com `c = 2 × posições`, há `2 × níveis × [c(c−1)/2 + 2c]` caminhos por tala.
O arranjo 2 × 3 mantém seus 84 caminhos; o exemplo 2 × 2 tem 56.

Domínio numérico implementado: 2 a 20 posições e 2 a 20 níveis, em malha
retangular completa, com as demais condições físicas e resistentes
conferidas. Esses limites não são limites universais da norma. Mantido o
controle do modelo escalar de bloco: `e a/J ≤ 1/n` e resultante de cada
subgrupo limitada por `|V|/2`. A forma `1/6` anterior era particular de seis
parafusos por ponta. Arranjos que excedem o domínio preservam os cálculos
locais e a pendência, sem aprovação automática. Não foi qualificada qualquer
malha arbitrária por apenas disponibilizar os campos.

## Exemplo baseado no JSON recebido

Fonte de entrada preservada em `tests/fixtures/w_splice_w200_user_v3.json`.
Resultado recebido indicava interferências de geometria, acesso e política
pendente; não foi reutilizado como cálculo da nova geometria.

Perfil W 200 × 52,0 (H), suas propriedades, aços, espessuras, parafusos M20,
talas externas sem internas e ações foram preservados:
N = −52.000 kgf; M = +200 kgf·m; V = +200 kgf.

| Entrada da alma | JSON recebido | Exemplo corrigido |
|---|---:|---:|
| Altura de cada tala | 200 mm | 150 mm |
| Posições longitudinais por ponta | 2 | 2 |
| Níveis na altura | 3 | 2 |
| Passo longitudinal | 70 mm | 80 mm |
| Passo vertical | 70 mm | 90 mm |

A altura livre declarada no perfil é 157 mm. A tala de 150 mm mantém
3,5 mm de folga por borda nesse envelope, superior aos 3 mm informados.
As bordas verticais dos furos ficam em 30 mm; as demais verificações de
espaçamento, montagem e domínio foram executadas com os dados preservados.

Arquivo importável: `examples/emenda_W200_convencional_NMV_R02.json`.
As duas talas da alma medem 310 × 150 × 8 mm. Total de 32 parafusos:
24 nas mesas e 8 na alma. Resultado: `LOCAL_CHECKS_PASS_WITHIN_SCOPE`,
294 verificações, maior índice 0,508364, governado pelo corte de parafuso da
mesa. Sem interferências de montagem nesse exemplo. A estabilidade global
dos membros permanece externa; esse resultado não a certifica.

## Validação

55 testes passaram em processos separados: 44 de cálculo/importação/Word,
3 de interface direta e 8 de pacote/catálogo. A comparação 2 × 3 mantém as
solicitações e resistências do motor anterior para 16 combinações de sinais
e topologias. Malhas 2 × 2, 2 × 4, 3 × 2, 3 × 3 e 4 × 4, com V nos dois
sentidos, foram comparadas com solução independente por minimização de
energia sujeita às três equações de equilíbrio do grupo. Conferidos
equilíbrio global das talas, contagem de caminhos, seleção física dos
subgrupos e dedução da quantidade real de furos.

JSON antigo recebido e contratos R01 importados sem perda dos esforços;
round-trip do exemplo R02 idêntico. Word resumido com duas tabelas; completo
mantém as três tabelas do relatório existente. Desenho do exemplo inspecionado
visualmente. Hash do pacote local e arquivos de origem verificados pelo loader.

## Correção da sincronização dos controles após o reboot

Na conferência do app publicado em 30/11/2026, o exemplo calculava com W 200,
mas o navegador mantinha W 310 no seletor e o estado anterior de outros
controles. Alterar apenas os valores padrão de widgets com chave não enviava
uma atualização explícita ao cliente Streamlit 1.65.0.

Perfil, identificação, alternância das talas internas e caixas de seleção
passam a inicializar seu estado explicitamente, como já faziam os campos
numéricos. Isso se aplica tanto aos exemplos quanto aos projetos importados.
O teste de regressão reproduziu a ausência de `set_value` antes da correção;
os testes de interface e de integração do pacote exigem agora o envio dos
novos valores ao navegador, além da coerência dos resultados do cálculo.
Os dados técnicos do exemplo e o motor de cálculo permanecem iguais.
