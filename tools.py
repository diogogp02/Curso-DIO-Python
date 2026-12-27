"""Definição das ferramentas (function calling) expostas ao modelo via OpenRouter."""

from __future__ import annotations

from typing import Callable
import pandas as pd

from src.metrics import (
    clientes_unicos,
    receita_media_por_cliente,
    receita_por_mes,
    receita_total,
    taxa_cancelamento,
    ticket_medio,
    top_cidades_receita,
    total_pedidos,
)

_FILTROS_COMUNS = {
    "categoria": {
        "type": "string",
        "description": (
            "Nome opcional da categoria para filtrar (ex: 'Eletrônicos', 'Casa e Cozinha', "
            "'Moda', 'Esportes', 'Beleza'). Omita se a pergunta for sobre toda a loja."
        ),
    },
    "data_inicio": {
        "type": "string",
        "description": "Data inicial opcional no formato YYYY-MM-DD (ex: '2025-03-01').",
    },
    "data_fim": {
        "type": "string",
        "description": "Data final opcional no formato YYYY-MM-DD (ex: '2025-03-31').",
    },
}

TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "calcular_receita_total",
            "description": (
                "Calcula o faturamento/receita total em reais (R$) apenas de pedidos concluídos. "
                "Use quando o usuário perguntar quanto a loja vendeu, faturou ou qual a receita total, "
                "com ou sem filtro de categoria e período de datas."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "contar_pedidos",
            "description": (
                "Conta a quantidade de pedidos concluídos. "
                "Use para perguntas como 'quantos pedidos foram feitos/concluídos?', "
                "com ou sem filtro de categoria e período."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calcular_ticket_medio",
            "description": (
                "Calcula o valor médio por pedido concluído (receita total dividido pelo número de pedidos). "
                "NÃO use para média por cliente (nesse caso use calcular_receita_media_por_cliente)."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "contar_clientes_unicos",
            "description": (
                "Conta quantos clientes distintos tiveram pelo menos um pedido concluído. "
                "Use para perguntas sobre base ativa ou número de clientes únicos."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calcular_receita_media_por_cliente",
            "description": (
                "Calcula quanto cada cliente único gerou de receita em média (receita total / clientes únicos). "
                "Use quando perguntarem 'receita média por cliente', 'gasto médio por cliente' ou 'ARPU'."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calcular_taxa_cancelamento",
            "description": (
                "Calcula o percentual de pedidos cancelados em relação ao total de pedidos. "
                "Use quando perguntarem sobre taxa, índice ou porcentagem de cancelamento."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_receita_mensal",
            "description": (
                "Retorna a evolução mês a mês da receita e do número de pedidos concluídos. "
                "Use para perguntas sobre qual foi o melhor/pior mês, tendência ou vendas por mês."
            ),
            "parameters": {"type": "object", "properties": _FILTROS_COMUNS, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_top_cidades",
            "description": (
                "Retorna o ranking das cidades que mais faturaram em pedidos concluídos. "
                "Use quando perguntarem 'quais cidades mais vendem?', 'top 5 cidades' ou ranking regional."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    **_FILTROS_COMUNS,
                    "top_n": {
                        "type": "integer",
                        "description": "Quantidade de cidades no ranking (padrão: 5).",
                        "default": 5,
                    },
                },
                "required": [],
            },
        },
    },
]


def _receita_mensal_json(
    df: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    mensal = receita_por_mes(df, categoria=categoria, data_inicio=data_inicio, data_fim=data_fim)
    return {
        "metrica": "receita_por_mes",
        "serie": mensal.to_dict(orient="records"),
        "filtros": {
            "categoria": categoria or "Todas",
            "data_inicio": data_inicio or "início da base",
            "data_fim": data_fim or "fim da base",
        },
    }


TOOL_FUNCTIONS: dict[str, Callable] = {
    "calcular_receita_total": receita_total,
    "contar_pedidos": total_pedidos,
    "calcular_ticket_medio": ticket_medio,
    "contar_clientes_unicos": clientes_unicos,
    "calcular_receita_media_por_cliente": receita_media_por_cliente,
    "calcular_taxa_cancelamento": taxa_cancelamento,
    "consultar_receita_mensal": _receita_mensal_json,
    "consultar_top_cidades": top_cidades_receita,
}


def executar_ferramenta(nome: str, argumentos: dict, df: pd.DataFrame) -> dict:
    """Executa a função solicitada pelo modelo pelo nome, passando o DataFrame limpo."""
    func = TOOL_FUNCTIONS.get(nome)
    if func is None:
        return {"erro": f"Ferramenta desconhecida: {nome}"}

    args_validos = {k: v for k, v in (argumentos or {}).items() if v is not None and v != ""}
    try:
        return func(df, **args_validos)
    except TypeError as exc:
        return {"erro": f"Parâmetros inválidos para {nome}: {exc}"}
