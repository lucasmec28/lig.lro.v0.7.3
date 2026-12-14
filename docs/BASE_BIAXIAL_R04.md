# Base W sem enrijecedores · R04

A R04 calcula uma combinação estática na face da placa, em kN e kN·m. A ligação usa quatro hastes iguais em um retângulo centrado, perfil W centrado, chapa retangular, arruelas soltas e graute curado. O resultado é parcial. Esta rotina não classifica a rigidez rotacional da base.

## Como reproduzir

1. No catálogo, abra **Base W sem enrijecedores · flexão biaxial**. Selecione **Placa flexível · MITC4**.
2. Use **Carregar exemplo com seis esforços** na barra lateral ou importe [o exemplo em JSON](../examples/Base_W_biaxial_seis_esforcos_R04.json). O botão substitui os dados na tela.
3. Confira a geometria, o aço, o contato com o graute, a área resistente da rosca, o comprimento deformável e a rigidez de apoio. A rigidez por haste é E At/Le. O comprimento equivalente não é necessariamente o embutimento.
4. Confira esforços, mapas, índices por componente e avisos. Nas duas memórias constam a hipótese do corte e os esforços por haste. A detalhada acrescenta equações, controle de malha, seções e verificações locais.

Projetos JSON antigos, sem o campo `model`, entram na [R03](BASE_BIAXIAL_PLACA.md). A nova exportação é versão 2. O campo `model` define o cálculo. O campo `flexible` controla exclusivamente a comparação opcional da R03. Para comparar, desative a torção antes de selecionar o modelo anterior. O programa rejeita Mz fora do modo MITC4 com corte pelos chumbadores.

## Modelo e convenções

A origem está no centro da placa. O eixo x é paralelo às mesas e y à alma. A aplicação usa N positivo em compressão, Mx = ΣyR e My = −ΣxR. As reações R incluem apoio positivo e trações negativas. Mz positivo é anti-horário. Leve os esforços à face da placa uma única vez.

- **N, Mx e My.** O elemento MITC4 representa a flexão de uma placa de Mindlin com três graus de liberdade por nó. A projeção das mesas e da alma acompanha uma seção rígida. O painel entre as mesas pode fletir. E = 200 GPa e ν = 0,30. Os furos poligonais são descontados. A arruela é representada pela média ponderada de deslocamento da área quadrada externa ao furo. A distribuição de força é a transposta do mesmo operador, preservando a posição da resultante.
- **Contato.** Cada apoio reage com kc A máx(w, 0). A haste reage com ka máx(−w médio, 0). A solução aceita separação, contato parcial ou total e não admite tração no graute. A alavanca representada pelo contato já está na reação axial. O vetor rígido é comparativo. Cada verificação usa as quatro trações do mesmo estado equilibrado.
- **Vx, Vy e Mz.** Admitindo rigidez no plano, quatro rigidezes transversais iguais e contato imediato, J = Σ(x² + y²), Vxi = Vx/4 − Mz yi/J e Vyi = Vy/4 + Mz xi/J. Os cálculos internos usam N e mm. A soma vetorial deve recuperar as três ações. Não há crédito por atrito no caminho pelas hastes. A torção também entra nos filetes por meio de Jw = Ix + Iy. Para atrito ou chave, só se aceita Mz nulo e o dispositivo é verificado externamente.
- **Placa.** Os quatro cortes no perímetro externo do W integram as reações nodais de apoio e de arruela no respectivo balanço. A referência elástica de momento é (fy/1,10) b líquido t²/6. Descontam-se as cordas dos furos interceptados. A flexão média não substitui a avaliação local. O pico de von Mises usa momentos por largura nos pontos de Gauss e não inclui tensões de membrana.
- **Aço e ancoragem.** Faz-se a interação quadrática da NBR 8800, 6.3.3.4 por analogia, com rosca no plano de corte. Mantêm-se os controles independentes do aço e do concreto pelo ACI 318-19 e da flexão da haste pelo DG1. O índice combinado do ACI tem definição própria. Os fatores dos métodos não são intercambiáveis.

## Decisões de uso

**Sem folga** é uma hipótese de mobilização inicial do corte. Não altera o diâmetro real, a resistência da seção, o desenho ou as verificações de montagem. Não assegura que as quatro hastes entrem em contato na obra. Na NBR 8800, conferir 6.3.3.3, 6.3.6.1 e 6.7.2.3 a 6.7.2.5. A verificação específica da arruela soldada não se aplica à arruela solta. A ABECE 007, 10.2, limita os furos para seu procedimento e exige preenchimento acima dos limites de sua tabela. O resultado permanece condicionado ao detalhe executado.

O controle da haste com apoio lateral no topo do graute usa braço tp. A comparação sem contenção lateral considera o corte no meio da chapa, αM = 1 e braço hgraute + tp/2 + db/2. O segundo momento substitui o primeiro na comparação. Comprovar a hipótese de apoio, principalmente onde houver levantamento.

Para Mz diferente de zero, as verificações de borda separam as componentes dirigidas a cada face. A triagem de arrancamento por alavanca do concreto distribui a área projetada por haste. São analogias entre a distribuição da ABECE e os parâmetros de resistência do ACI. Exigem conferência independente do grupo. Conferir separadamente o empenamento restringido do perfil aberto, as condições reais de transferência de corte, a flexão no plano e a fundação. O aplicativo não emite aprovação global.

## Controles numéricos

A rotina compara duas malhas. Quando a variação das forças supera 3%, tenta um terceiro refino. Controla a maior diferença individual em relação à maior tração, a soma das trações e a compressão total. O denominador de cada comparação é limitado inferiormente a 1 N ou 1% da maior resultante, o que for maior. Sem convergência das forças, não há resultado R04 nem troca automática de modelo. As variações permitidas para considerar estáveis os picos de pressão e tensão são 5% e 10%. Esses são critérios numéricos internos. Um pico instável exige revisão local.

O teste de flexão de cinco elementos distorcidos reproduz a solução analítica do manual de verificação do Abaqus. O ensaio automático usa o elemento do app. O teste de Navier, o equilíbrio reintegrado e a comparação com Ritz cobrem outros aspectos do modelo. Nenhum desses testes substitui uma validação experimental da ligação.

### Comparação com a memória analítica R01

Série B a 5% das ações, sem corte. Chapa 340 × 470 × 19 mm, perfil I idealizado com d/bf/tw/tf = 250/180/8/12 mm, hastes em (±120, ±185) mm, furos de 45 mm, arruelas de 75 mm, ka = 107,5 kN/mm e kc = 20 N/mm³. A comparação usa posições físicas, pois os números das hastes são invertidos entre os documentos.

| Caso | N (kN) | Mx / My (kN·m) | T máx. Ritz (kN) | T máx. MITC4 (kN) |
|---|---:|---:|---:|---:|
| B1 | −5 | 0,30 / 0,20 | 2,067 | 2,069 |
| B2 | 5 | 1,10 / 0,75 | 1,550 | 1,570 |
| B3 | −5 | 1,10 / 0,75 | 4,101 | 4,112 |

Em B2, na haste (−120, −185) mm, a comparação é 0,366 kN por Ritz e cerca de 0,211 kN por MITC4. Ritz usa núcleo retangular rígido e distribuição anular. O MITC4 usa a projeção em I e a arruela quadrada. A proximidade da força máxima não garante a mesma distribuição. Os três picos de tensão mudaram cerca de 18% no refino. As forças convergiram, mas a tensão local ficou pendente.

### Exemplo na tela

W 250 x 44,8, chapa 340 × 470 × 25 mm, N = −35 kN, Mx = 4 kN·m, My = 1,5 kN·m, Vx = 6 kN, Vy = −8 kN e Mz = 0,75 kN·m. A H1 tem a maior tração (17,201 kN) e a H2 o maior corte (3,311 kN). C = 0,520 kN. O exemplo usa o perfil do catálogo e não reproduz a seção idealizada da série B. O estado esperado é **REVISAR DETALHE**.

## Referências

- [Cloete, R. (2017). Behaviour and design of unstiffened steel column base connections under uniaxial and biaxial bending, §1.3](https://repository.up.ac.za/server/api/core/bitstreams/3a3aeefe-5118-4f4b-9903-c11c719d6c10/content#page=26). Separação das ações. A campanha se concentrou em flexocompressão.
- [ABECE 007:2022](https://site.abece.com.br/wp-content/uploads/2022/11/PROJETO-DE-FIXACOES-COM-CHUMBADOR-ES-MECANICOSsem-corte_161122.pdf). Itens 10.1 e 10.2, figuras 10.6, 11.2, 11.5 e 11.6.
- [IDEA StatiCa Connection, General theoretical background](https://www.ideastatica.com/support-center/theoretical-background/general-theoretical-background). Componentes de ancoragem e apoio unilateral.
- [Abaqus Verification Guide, Patch test for plate bending](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEVERRefMap/simaver-c-platebendpatch.htm). Caso de cinco quadriláteros distorcidos.
- ABNT NBR 8800:2024, versão corrigida em 2025, itens 6.2, 6.3, 6.5 e 6.7. AISC Design Guide 1, 3ª edição, §§4.3.2 e 4.3.3. ACI 318-19, cap. 17.
