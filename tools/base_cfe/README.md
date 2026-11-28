# Modelo local de base — desenvolvimento

Não faz parte do pacote Streamlit. Não fornece aprovação estrutural.

Objetivo autorizado: obter a distribuição elástica de esforços na placa,
chumbadores e nervuras, com pressão unilateral de apoio. As ações N/M/V
já são combinadas e majoradas pelo usuário; análise global fica no Robot.
Não adicionar verificações de concreto armado, rigidez global ou outras
tipologias a partir dos programas auxiliares recebidos.

## O que está implementado

- Geometria sólida do W, placa com furos, seis nervuras configuráveis,
  chumbadores externos/internos/mistos, arruelas, graute e bloco informado.
- Malha tetraédrica quadrática C3D10, otimização das regiões curvas e
  rejeição de jacobianos não positivos antes de calcular.
- Interfaces soldadas conformes. Os nós de aço e concreto são separados
  nas interfaces de contato; o fuste do chumbador não fica colado ao bloco.
- Hastes com diâmetro de passo e comprimento informado. Extremidades
  inferiores vinculadas a superfícies circulares no concreto, conforme
  a alternativa do DG1 D.4.1. Sem assumir rigidez infinita da fundação.
- Porca representada por colar elástico de altura e área líquida de apoio
  explicitamente fornecidas. Arruela com furo próprio, ligada à porca/haste.
  Isso é uma idealização declarada, não uma porca hexagonal medida.
- Contato placa–graute com atrito 0,45; arruelas soldadas ou apoiadas
  conforme declaração da montagem. Sem protensão inventada.
- Simetria opcional no plano da alma, somente para geometria simétrica,
  mantendo metade das cargas e registrando o domínio efetivamente modelado.
- Trações distribuídas no topo, com M_topo = M_base − V·H. Integração
  consistente nas faces quadráticas, conferindo N, M e V após discretizar.
- Materiais elásticos e pequenos deslocamentos: não introduzir um novo
  P-delta global pelo trecho numérico de coluna. O contato continua unilateral.
- Execução rastreada por hashes; saída antiga removida antes de calcular;
  resultado incompleto, encerrado, sem vínculo ou sem tempo final é rejeitado.

O arquivo `model.msh` permite inspecionar a geometria antes da separação dos
nós de contato. A conectividade efetiva de análise está em `mesh.json` e
`base.inp`. Não calcular diretamente o MSH como se suas interfaces fossem
soldadas; o exportador separa os corpos e confere que materiais diferentes
não recebem o mesmo elemento.

## Solução e limites atuais

Dependências de desenvolvimento em `requirements.txt`; executável externo
CalculiX 2.24. Binários e fontes recebidos de terceiros não são redistribuídos.

```bash
python -m tools.base_cfe.run --mesh-json /caminho/mesh.json \
  --output-dir /caminho/execucao --executable /caminho/ccx_2.24 \
  --library-dir /caminho/bibliotecas
```

O método `mortar` representa contato normal duro. A alternativa de diagnóstico
`--contact-method penalty` usa o significado documentado de HARD no CalculiX:
aproximação por penalidade, não contato exato. Seu erro de penetração deve
ser medido antes de utilizá-la. O solver iterativo não se mostrou adequado
ao teste com atrito; o adaptador registra a opção usada e não aceita uma
execução que não convergiu.

As verificações de software (equilíbrio das cargas e rejeição de saída antiga)
passaram. As malhas iniciais foram geradas e as interfaces inspecionadas nos
dados. Os exemplos oficiais `beam10p` e `testmortar` reproduziram seus arquivos
de referência. O teste próprio `contact_patch.py`, com C3D10 em compressão
uniforme, concluiu tanto com mortar quanto por penalidade e reproduziu a
reação e o deslocamento analíticos, incluindo a complacência da penalidade.
Isso **não qualifica a base**: os testes do conjunto com chumbadores ainda
não forneceram uma solução final validada. O teste isolado não abrange
separação, ancoragem ou nervuras; sua finalidade é localizar a dificuldade
numérica, sem criar verificações estruturais adicionais.

```bash
python -m tools.base_cfe.contact_patch --executable /caminho/ccx_2.24 \
  --output-dir /caminho/diagnostico --library-dir /caminho/bibliotecas
```

Faltam concluir a solução do conjunto, recuperar/conferir esforços e
comparar resultados com refinamento e referências. Só então integrar às
verificações existentes, à interface, ao JSON e às duas tabelas do Word
resumido. Não anunciar a base como concluída nem iniciar outra família.

## Fontes

- AISC DG1, 3ª edição, Apêndice D: geometria, vínculos, contato e recuperação
  de esforços; não é uma regra de rateio igual entre chumbadores/nervuras.
- Gomez (2010), tese recebida, seção 5.2.1 e 5.4. A montagem experimental
  e as simplificações do modelo publicado são registradas separadamente.
- Manual oficial CalculiX 2.24: C3D10, CONTACT PAIR, SURFACE BEHAVIOR,
  FRICTION, TIE, SECTION PRINT e STEP. Em particular, omitir SURFACE BEHAVIOR
  em mortar significa contato duro; escrever HARD no método de penalidade
  tem significado numérico diferente.

As conversões corretas já foram autorizadas pelo usuário. Não pedir novamente
o ZIP experimental, a tese, aprovação do motor ou decisão de unidades.
