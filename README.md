# Data Pilot — Painel de Vendas com Chat IA (Python + Streamlit + OpenRouter)

O **Data Pilot** é uma aplicação analítica em camadas construída em Python puro (sem framework de agentes) que une:

1. **Painel de Vendas** interativo (Streamlit + Plotly), filtrável por categoria e período de datas.
2. **Conversa com os Dados**, em que um modelo de linguagem via **OpenRouter** (`openrouter/free`) escolhe automaticamente qual função Python executar para responder perguntas em português.

> **Regra central do projeto:** *o Python calcula, a IA só explica.* Assim, os números exibidos no chat batem sempre com os números do painel, sem alucinações numéricas.

---

## Origem dos Dados

O projeto espera um arquivo bruto em `data/raw/sales.csv` com as colunas:

`pedido_id`, `data_venda`, `cliente_id`, `categoria`, `produto`, `quantidade`, `preco_unitario`, `cidade`, `status`

- Este repositório inclui uma base **sintética de exemplo** (`data/raw/sales.csv`) já com formatos de data mistos, variações de `status` e duplicatas propositais para exercitar a limpeza de dados.
- Para usar o `sales.csv` oficial do repositório base do desafio ([guicarvalho/do-dataset-ao-insight](https://github.com/guicarvalho/do-dataset-ao-insight)), basta substituir `data/raw/sales.csv` (e, se algum nome de coluna mudar, ajustar o mapeamento em `src/data_prep.py`) e rodar novamente `python -m src.data_prep`.

---

## Arquitetura do Projeto

```text
data-pilot/
├── app.py                   # Interface Streamlit com 2 menus (Painel e Chat)
├── data/
│   ├── raw/sales.csv        # Base bruta de exemplo
│   └── processed/sales_clean.csv  # Base limpa (separador ';' e decimal ',')
├── src/
│   ├── data_prep.py         # Limpeza, padronização de status, datas e receita
│   ├── metrics.py           # Funções de cálculo (pedidos concluídos + cancelamento)
│   ├── tools.py             # Schemas JSON e roteamento das ferramentas
│   └── agent.py             # Chamada direta à API do OpenRouter (tool calling)
├── tests/
│   └── test_metrics.py      # Verificação de consistência entre painel e ferramentas
├── .env.example             # Modelo de configuração (sem chaves reais)
├── .gitignore               # Garante que .env nunca seja versionado
└── requirements.txt         # Dependências Python
```

---

## Como Instalar, Configurar e Rodar

### 1. Criar ambiente virtual e instalar dependências

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 2. Configurar variáveis de ambiente (`.env`)

1. Crie uma conta gratuita no [OpenRouter](https://openrouter.ai/) e gere sua API key.
2. Copie `.env.example` para `.env`:
   ```bash
   cp .env.example .env
   ```
3. Preencha `OPENROUTER_API_KEY` no arquivo `.env`. O modelo padrão já vem como `openrouter/free`.

> O arquivo `.env` está listado no `.gitignore` — **nunca** faça commit da sua chave real.

### 3. Preparar a base e validar os testes

```bash
python -m src.data_prep
python -m tests.test_metrics
```

### 4. Executar o aplicativo

Use `streamlit run` (não `python app.py`):

```bash
streamlit run app.py
```

---

## Ferramentas Disponíveis para o Modelo

Todas as ferramentas aceitam filtros opcionais de `categoria`, `data_inicio` (`YYYY-MM-DD`) e `data_fim` (`YYYY-MM-DD`):

| Ferramenta | Descrição |
| :--- | :--- |
| `calcular_receita_total` | Receita total (R$) apenas de pedidos concluídos |
| `contar_pedidos` | Total de pedidos únicos concluídos |
| `calcular_ticket_medio` | Receita total dividida por pedidos concluídos |
| `contar_clientes_unicos` | Clientes distintos com pelo menos um pedido concluído |
| `calcular_receita_media_por_cliente` | **[Melhoria]** Receita média por cliente único (ARPU simples) |
| `calcular_taxa_cancelamento` | Percentual de pedidos cancelados sobre o total |
| `consultar_receita_mensal` | Evolução mês a mês de receita e pedidos concluídos |
| `consultar_top_cidades` | **[Melhoria]** Ranking das cidades que mais faturam (`top_n`, padrão 5) |

---

## Melhorias Implementadas

Além do escopo base das aulas, foram adicionadas:

1. **Nova métrica:** `receita_media_por_cliente` no painel e como ferramenta no chat.
2. **Novo gráfico:** *Top 5 Cidades por Receita* (barras horizontais no Plotly).
3. **Filtro por período de datas:** todas as ferramentas aceitam `data_inicio` e `data_fim` (`YYYY-MM-DD`), além de `categoria`.
4. **Auditoria no chat:** expander exibindo exatamente qual ferramenta, argumentos e JSON retornado pelo Python foram usados em cada resposta.
5. **Portfólio e qualidade:** README estruturado, `.env.example`, `.gitignore` e teste automatizado em `tests/test_metrics.py`.

> **Observação sobre `openrouter/free`:** modelos gratuitos variam em velocidade, limite de uso (HTTP 429) e qualidade de *tool calling*. Caso troque de modelo no `.env`, confirme no OpenRouter se o novo modelo suporta *function/tool calling*.

---

## Checklist Final antes da Entrega

- [x] `.env` no `.gitignore` e apenas `.env.example` versionado
- [x] Base limpa salva e lida com `;` e `,`
- [x] Métricas do chat e do painel usam as mesmas funções Python (`tests/test_metrics.py`)
- [ ] Adicionar prints reais do painel e de uma conversa respondida ao rodar localmente com sua chave
