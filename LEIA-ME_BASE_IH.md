# Ligações LRO · Base I/H 3D · R34

Esta versão inclui o aplicativo completo e os testes da verificação em lote. Os arquivos de projetos do usuário ficam separados. Para abrir uma base existente, importe o JSON no painel lateral do cartão **Base I/H · flexão biaxial 3D**.

## Execução local no Windows

Extraia o ZIP e abra o PowerShell na pasta que contém `app.py`. Com Python 3.12 de 64 bits instalado, execute os comandos abaixo. A instalação inicial das dependências usa a internet.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Nas próximas aberturas, basta o último comando. Mantenha a janela aberta enquanto o cálculo estiver rodando. Para encerrar o servidor, use Ctrl+C.

## Como usar

- [Combinações de esforços e aproveitamentos](docs/BASE_IH_COMBINACOES.md)
- [Bitolas, arruelas e detalhes usados no cálculo](docs/BITOLAS_BASE_IH.md)

Para o mesmo detalhe, os casos são resolvidos em sequência. O tempo de cálculo depende da seção, da malha e do contato no apoio. Comece pelos casos de interesse. Confira os avisos de interferência, as hipóteses de montagem e os limites de validação antes de adotar a ligação.
