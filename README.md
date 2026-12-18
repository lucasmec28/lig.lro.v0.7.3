# Ligações LRO · revisão de 18/12/2026

- [Topo de pilar W/HP · viga soldada · R02](docs/TOPO_W_HP_R02.md). Verificação analítica, enrijecedores opcionais, múltiplas combinações, desenho cotado e memórias Word. Cartão em estudo.
- [Base I/H 3D com várias combinações](docs/BASE_IH_COMBINACOES.md). Importação e exportação em JSON, espessuras adicionais, filetes digitados e envoltória por critério.
- [Base W biaxial • R31](docs/BASE_W250_R31.md). Entrada direta pelo modelo 3D do W 250 × 44,8, sem enrijecedores. Moldura verde no escopo local, com filetes e apoio deformável. Arruelas soltas com corte ficam em triagem. A prancha cotada e os alertas acompanham as duas memórias Word.
- [Base W biaxial • R30](docs/BASE_W250_R30.md). Verificação por fileira, sensibilidade da raiz das hastes, controle do fuste e memórias Word atualizadas. Moldura laranja.

- [Base W biaxial • R29](docs/BASE_W250_R29.md). Corte por fileiras ou arruelas soldadas, verificação das arruelas e interação local do metal-base. Duas séries do exemplo Bt44_5. Em validação, com moldura laranja.

- [Base W biaxial • R28](docs/BASE_W250_R28.md). Conferência de soldas, ancoragem e armadura nas quatro rigidezes, montagem da porca e leitura dos índices nas memórias. Estudo com moldura laranja.

- [Base W biaxial • R27](docs/BASE_W250_R27.md). Apoio unilateral deformável, sensibilidade da rigidez e transição do grupo de hastes. Continua em estudo, com moldura laranja.

- [Base W biaxial • R25](docs/BASE_W250_R25.md). Filetes independentes nas mesas e na alma, penetração total em estudo e comparação de 94 casos. Moldura laranja.

- [Tala dupla de viga em viga](docs/TALA_DUPLA_VIGA_VIGA.md). Três exemplos com combinações e recortes diferentes.
- [Qual rotina de placa de base usar](docs/BASES_W.md). Selecione o cartão conforme o caminho do corte, a posição das hastes e os momentos aplicados.
- [Base W biaxial R03](docs/BASE_BIAXIAL_PLACA.md). **Recalcule casos anteriores que usaram a interação do DG1**. A resistência parcial podia ser superestimada se a placa atingisse o limite de flexão antes da tração nas hastes.
- [Ancoragem e corte](docs/BASE_BIAXIAL_ANCORAGEM.md) e [base rotulada Tipo 2](docs/BASE_ROTULADA.md). Os relatórios indicam as limitações e verificações externas.
- [Situação e próximos passos](docs/FILA_LIGACOES.md).

LRO Ligações 0.9.73 · candidata de contato direto e composição nominal


### Viga na alma de viga · duas talas R01

O cartão **Alma de viga · duas talas** inclui recortes de mesa, chapa central,
enrijecedor oposto opcional e memórias em Word. Consulte o
[roteiro de uso e as limitações](docs/TALA_DUPLA_VIGA_VIGA.md).

### Viga na alma da coluna com duas talas · R02.1

No catálogo, escolha **Alma de coluna · duas talas**. Para a nervura rente à coluna
(u = 0), o quadro compara os índices de entrada aos do mínimo de 45 kN quando
aplicável. A revisão acrescenta sugestões de montagem, faixas junto aos campos,
entradas em kN ou kgf e dois exemplos adicionais. A rotação e a estabilidade do conjunto ficam a cargo da análise externa. Consulte o [roteiro da R02.1](docs/DUAS_TALAS_R02.md)
e as [hipóteses de cálculo](docs/DUAS_TALAS_R01.md).

Para executar diretamente do GitHub, mantenha os diretórios do repositório
e rode `streamlit run app.py`. Para uso portátil com quatro arquivos, gere
a extensão em uma cópia do repositório com `python build_w_gusset_overlay.py`.

END PLATE DE MOMENTO EP-M-R01 · 27/11/2026

Revisão de uso das variantes 4E, 4ES, 8ES e MRE1/2: nota dos esforços,
entradas organizadas, resultado por componente e desenho com cabeçalho menor.
Word resumido com duas tabelas; completo com desenvolvimento por caso sem
repetir as envoltórias. Resistências preservadas; avisos reais e condições do
método permanecem identificados. Errata DG39 de 25/11/2024 conferida.
Consulte docs/END_PLATE_MOMENT_R01.md. Publicar app.py, dg39_candidate.zip e
requirements.txt juntos.

END PLATE EP-NV-R03 · BARRA INCLINADA E CONVENÇÃO DOS ESFORÇOS · 27/11/2026

A rotulada NBR admite inclinação no plano da alma. Informe N paralelo e V
perpendicular à barra, com os sinais do croqui e já combinados/majorados.
Não decomponha antes: o app transforma N/V para a chapa vertical e projeta
o corte do perfil. Ângulo positivo sobe ao se afastar da coluna; negativo
desce. A nota fica junto às entradas e aparece nas memórias Word.

As soldas das mesas usam suas gargantas oblíquas. Quando necessário, o painel
pede processo e posição de soldagem para a perda Z; ausência de dados mantém
essa verificação pendente e libera os demais resultados. A memória resumida
continua com duas tabelas. Consulte docs/END_PLATE_EP_NV_R03.md.
Publicar app.py, dg39_candidate.zip e requirements.txt juntos.

END PLATE EP-NV-R02 · FILETES INDEPENDENTES · 27/11/2026

Em “Soldas e montagem”, a rotulada agora tem “Filete da alma (mm)” e
“Filete das mesas (mm)”, com limites de detalhamento visíveis. As pernas
respectivas são usadas nas gargantas, comprimentos úteis, metal-base,
interferências, desenho e Word. Projetos antigos mantêm o valor único nas
duas juntas ao serem abertos; nenhum valor de projeto é corrigido sozinho.
O aviso SCI de gabarito é identificado como recomendação complementar.
Consulte docs/END_PLATE_EP_NV_R02.md. Publicar app.py, dg39_candidate.zip e
requirements.txt juntos para atualizar o Streamlit.

END PLATE ROTULADA EP-NV-R01 · 27/11/2026

Chapa de altura total soldada à alma e às duas mesas. Conforme o critério
definido pelo responsável: V na alma e em suas soldas; N na seção completa,
em tração ou compressão. Inclui alavanca dos parafusos, soldas, metal-base,
chapa e verificações locais da coluna. A memória resumida tem exatamente
duas tabelas; a completa inclui o desenvolvimento e o croqui.

Foram substituídas as pendências invariáveis por verificações do modelo
nominal declarado. A classificação como rótula permanece uma decisão da
análise estrutural; esta rotina não calcula a curva momento–rotação nem
forças induzidas pela rotação. Compressão especifica faces da chapa/coluna
usinadas e ajustadas para contato, conforme NBR 6.6.2.

Fontes em end_plate_overlay/; critérios e limites em docs/END_PLATE_EP_NV_R01.md.
Atualização: publicar app.py, dg39_candidate.zip e requirements.txt juntos.
O codigo_lro.zip permanece inalterado. O catálogo identifica a opção como
“End plate · rotulada · NBR V + N / opção SCI”; a tela mostra EP-NV-R01.

CORREÇÃO SP-R01 · 27/11/2026

Single plate: cordões contínuos inferiores a max(4w; 40 mm) passam a usar
wcalc=min(w; L útil/4), conforme a alternativa da NBR 8800, 6.2.6.2.3, com
aviso e cálculo/exportação liberados. Folga de montagem insuficiente agora
é distinguida de sobreposição física das mesas. Falhas resistentes e
pendências do modelo permanecem visíveis. Consulte docs/SINGLE_PLATE_SP_R01.md.
Fontes em single_plate_overlay/; o mesmo build_w_gusset_overlay.py recompõe
esta correção e o módulo W–gusset. Publique também requirements.txt para
reiniciar o processo do Streamlit e carregar o pacote atualizado.

ATUALIZAÇÃO WWG-R01 · 26/11/2026

O Catálogo inclui “Contraventamento W–gusset–coluna W”. A alma recortada da
diagonal é parafusada a uma face do gusset, com filetes nos dois lados da chapa
na mesa da coluna W. Tração e compressão são informadas em kN, já combinadas e
majoradas. O arranjo permite alterar posições longitudinais e linhas na altura.
Rosca no plano de corte é o padrão; o ajuste está no painel de materiais.

O detalhe mantém as duas folgas de 10 mm, a borda inferior paralela a 20 mm,
a borda superior a 35° do eixo e a altura total do W no trecho recortado.
O croqui acompanha a geometria atual. O exemplo é hipotético e identificado.

O Word resumido contém exatamente DUAS tabelas editáveis: entradas/propriedades
e resultados governantes. O completo inclui casos, croqui e critérios. Alterar
entradas exige recalcular antes de baixar um documento, evitando saída antiga.

Base: ABNT NBR 8800:2024 / Errata 1:2025 fornecida pelo usuário. Idealização
estática da extremidade por analogia a 6.1.8.2 adotada expressamente pelo
responsável técnico, em 26/11/2026; a MC registra a excentricidade geométrica
e essa decisão. A analogia não é apresentada como dispensa expressa para W.
Para a faixa de Whitmore, referência complementar: Dowswell, Engineering
Journal, 2006, p. 92: https://ej.aisc.org/index.php/engj/article/download/877/876

Comprimentos efetivos e vínculos de compressão devem ser informados com sua
referência. O módulo não deduz esses dados das folgas. Sem eles, mantém a
verificação correspondente pendente e permite as demais verificações e a
exportação. Avisos de detalhamento não bloqueiam todo o cálculo; uma geometria
fisicamente inválida não recebe aprovação nas verificações dependentes.
A verificação global permanece no Robot. Consulte docs/W_GUSSET_R01.md.

Os arquivos editáveis desta atualização estão em w_gusset_overlay/. Após editar,
execute python build_w_gusset_overlay.py e publique app.py e dg39_candidate.zip
juntos. Esta implantação também atualiza o comentário de requirements.txt para
reiniciar o processo e carregar os módulos novos. O pacote base permanece 0.9.73.

Mantenha os cinco arquivos na mesma pasta:
app.py, codigo_lro.zip, dg39_candidate.zip, requirements.txt e README.md.
Os dois ZIPs devem permanecer compactados; app.py valida e extrai o código ao iniciar.

Instale e execute:
python -m pip install -r requirements.txt
python -m streamlit run app.py

As rotas candidatas mantêm seus domínios e pendências de revisão indicados no aplicativo.

CORREÇÃO DE NAVEGAÇÃO · 26/11/2026: novas sessões abrem no Catálogo, sem iniciar
automaticamente a base nervurada. Escolha um cartão ou use “Tipo de ligação”
para acessar um formulário. A opção “Catálogo” do menu reabre a página inicial.
A galeria opcional das ligações existentes continua disponível. Naquela correção,
os motores de cálculo não foram alterados. Para atualizar, envie app.py e dg39_candidate.zip
juntos; o codigo_lro.zip permanece o mesmo. Entrada do Streamlit: app.py.

Verificação desta correção: python -m pytest -q test_catalogue_home.py
(requer pytest para executar os testes; não é dependência de produção).

NOVO: contato direto placa–chumbador, com EN 1993-1-8 complementar; arruela não soldada somente axial. Sem atrito, sem engaste fictício e sem deslocamento total de ELS inventado. Materiais/roscas/As reais, sem equivalência automática A36/EN. Fatores EN, NBR e ACI separados.

Seleção nas bases clássicas: Caminho resistente > Chumbadores > Contato direto placa–chumbador, EN complementar.
Seleção nervurada: Base nervurada · N + M + V · direta · revisão.

Resultado por família:
- I/H Tipo2 interno: fecha o escopo nominal P358 quando todos os consumidores, domínios, estados ACI e ELS atendem. hp é o trecho físico da alma, nunca L.
- I/H Tipo1 externo: fecha o escopo nominal P398 no envelope opcional da implementação e com todos os consumidores atendidos.
- Nas bases simples, qualquer tração de haste mantém pendente a verificação axial local da arruela/porca nesta composição. Não generalizar exemplos sem tração para casos com levantamento.
- Nervurada: fecha N+M+V no domínio publicado dos componentes normais e no envelope opcional de placa basal robusta, com verificação axial real da arruela. Mantém o benefício das nervuras em N/M e V integral na alma; não cria modelo membranar próprio. O exemplo ilustrativo de teste atende aos critérios delimitados; não corresponde a dados de uma obra do usuário.
- U de duas/quatro hastes: componentes diretos e ACI calculados, mas transferência completa da placa ainda parcial.

O envelope basal opcional é limite conservador do aplicativo, NÃO exigência normativa geral de base nervurada. Ele não converte capacidade de tração em capacidade de V; os consumidores de V são independentes. Fora do envelope é pendência de aplicabilidade, não falha física automática.

Somente graute integral curado, furos circulares normais/controlados e sem stand-off. Contornos de furos, filetes e arruelas devem caber fisicamente. Estados uniforme, dianteiro e oposto são conferidos; falhas e pendências são exportáveis em Word/JSON. Exemplos são demonstrações, não certificados de material ou de projeto.

Atendimento do escopo nominal delimitado não aprova fundação, bloco armado, solo, execução, estabilidade global nem rigidez rotacional. Consulte docs/DIRECT_ANCHOR_CANDIDATE.md dentro de codigo_lro.zip para requisitos e referências completos.

REVISÃO EDITORIAL: relatório Word resumido por família e critério, com IDs rastreáveis, fontes, solicitações e capacidades. Condições comuns e todas as falhas/pendências são preservadas. Indicadores internos de desenvolvimento não são apresentados como premissas físicas. O JSON completo permanece disponível como anexo eletrônico opcional. Cálculos resistentes e entradas da candidata anterior não foram alterados.


### Base W sem enrijecedores sob flexão biaxial

No repositório, execute `streamlit run app.py` na raiz. O cartão abre o [modelo 3D da R31](docs/BASE_W250_R31.md). Informe os cinco esforços no plano médio da placa. Os dados do fuste e os exemplos ficam no painel lateral. A rotina R03 por componentes permanece no histórico e nas regressões.

Para montar a distribuição portátil, execute `python build_w_gusset_overlay.py` em uma cópia do checkout. Para a R31, preserve também a pasta `w250`, incluindo os arquivos de resultados, e `docs/Comparacao_W250_R31.csv`. A maneira mais simples de rodar localmente é baixar e extrair todo o repositório.
