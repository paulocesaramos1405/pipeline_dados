# Pipeline de dados - Indicadores econômicos do Banco Central

Projeto da disciplina de Linguagens de Programação - Engenharia de Dados - UNIFOR
Professor: Alex Lima.

Aluna: Paulo César Ramos da Silva

## Sobre o projeto

O pipeline busca na API pública do Banco Central (SGS) quatro séries históricas desde 2000:

| Série | Código SGS |
|---|---|
| Dólar (venda) | 1 |
| Euro (venda) | 21619 |
| Selic diária | 11 |
| IPCA mensal | 433 |

Depois limpa os dados, calcula indicadores mensais e anuais (Selic ao ano, IPCA acumulado em 12 meses e juro real) e salva o resultado em CSV e em um banco SQLite.

A API do BCB só aceita consultas de até 10 anos, então a extração é feita em períodos de 10 em 10 anos.

## Estrutura

```
pipeline_dados/
├── src/
│   ├── main.py
│   ├── task.py
│   ├── pipeline.py
│   ├── tasks/
│   │   ├── extrair.py
│   │   ├── transformar.py
│   │   └── carregar.py
│   └── utils/
│       ├── logger.py
│       ├── decorators.py
│       └── excecoes.py
├── data/
│   ├── input.csv
│   ├── stage.csv
│   ├── output.csv
│   └── indicadores.db
├── logs/
│   └── execucao.log
├── tests/
├── pyproject.toml
├── .pre-commit-config.yaml
├── requirements.txt
└── README.md
```

## Etapas

**Extração** (`extrair.py`): baixa as quatro séries da API e salva tudo em `data/input.csv` com as colunas `data`, `valor` e `serie`. Verifica se vieram pelo menos 10.000 registros. Se a API cair, tenta 3 vezes e, se continuar fora, usa o `input.csv` da última execução (se existir).

**Transformação** (`transformar.py`): lê o `input.csv`, padroniza os nomes das colunas, converte data e valor, remove nulos e duplicados e agrupa por mês. Calcula:
- dólar e euro médios no mês e variação do dólar
- Selic anualizada: `((1 + selic_dia/100) ** 252 - 1) * 100`
- IPCA acumulado em 12 meses
- juro real: `((1 + selic) / (1 + ipca_12m) - 1) * 100`

O resultado vai para `data/stage.csv`.

**Carga** (`carregar.py`): lê o `stage.csv`, gera o resumo por ano em `data/output.csv` e grava as tabelas `indicadores_mensais` e `resumo_anual` no banco `data/indicadores.db`. No final confere se o número de linhas do banco é igual ao do stage.

## Conceitos usados

- `Task` é uma classe abstrata e cada etapa herda dela
- `Pipeline` recebe as tarefas, executa na ordem e para se alguma der erro
- Decorators em `utils/decorators.py`: `temporizador`, `registrar_tarefa` e `retry`
- Exceções próprias em `utils/excecoes.py` (`ExtracaoErro`, `TransformacaoErro`, `CargaErro`)
- Log em `logs/execucao.log` com o módulo `logging`

## Como executar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/main.py
```

Saída esperada:

```
Executando tarefa: Extrair
Tarefa Extrair finalizada com sucesso.

Executando tarefa: Transformar
Tarefa Transformar finalizada com sucesso.

Executando tarefa: Carregar
Tarefa Carregar finalizada com sucesso.

Pipeline executado com sucesso!
```

Exemplo do log:

```
[2026-12-09 20:30:12] Extrair: OK - 23.763s - 20604 registros
[2026-12-09 20:30:12] Transformar: OK - 0.184s - 20604 registros
[2026-12-09 20:30:12] Carregar: OK - 0.012s - 351 registros
```

## Testes

```bash
python -m pytest -v
```

Os testes não acessam a API, usam dados criados nos próprios testes.

Opcional, com pre-commit (roda ruff e os testes antes de cada commit):

```bash
pip install pre-commit ruff
pre-commit install
```
