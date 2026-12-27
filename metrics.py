"""Camada de cálculo de métricas de negócio do Data Pilot.

Regra central: o Python calcula todas as métricas; a IA apenas explica os resultados.
Métricas de faturamento e pedidos consideram exclusivamente pedidos com status 'concluido'.
"""

from __future__ import annotations

from typing import Optional
import pandas as pd


def _filtrar_base(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> pd.DataFrame:
    """Aplica filtros opcionais de categoria e intervalo de datas."""
    filtrado = df.copy()

    if categoria and categoria.strip().lower() not in {"todas", "all", "geral"}:
        cat_alvo = categoria.strip().lower()
        filtrado = filtrado[filtrado["categoria"].str.strip().str.lower() == cat_alvo]

    if data_inicio:
        dt_ini = pd.to_datetime(data_inicio, errors="coerce")
        if pd.notna(dt_ini):
            filtrado = filtrado[filtrado["data_venda"] >= dt_ini]

    if data_fim:
        dt_fim = pd.to_datetime(data_fim, errors="coerce")
        if pd.notna(dt_fim):
            filtrado = filtrado[filtrado["data_venda"] <= dt_fim]

    return filtrado


def _filtros_aplicados(
    categoria: Optional[str],
    data_inicio: Optional[str],
    data_fim: Optional[str],
) -> dict:
    return {
        "categoria": categoria if categoria and categoria.strip().lower() not in {"todas", "all", "geral"} else "Todas",
        "data_inicio": data_inicio or "início da base",
        "data_fim": data_fim or "fim da base",
    }


def receita_total(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """Calcula a receita total considerando apenas pedidos concluídos."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"]
    valor = round(float(concluidos["receita"].sum()), 2)
    return {
        "metrica": "receita_total",
        "valor": valor,
        "unidade": "BRL",
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def total_pedidos(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """Conta a quantidade de pedidos únicos concluídos."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"]
    valor = int(concluidos["pedido_id"].nunique())
    return {
        "metrica": "total_pedidos_concluidos",
        "valor": valor,
        "unidade": "pedidos",
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def ticket_medio(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """Calcula o ticket médio (receita total / pedidos concluídos)."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"]
    qtd = int(concluidos["pedido_id"].nunique())
    valor = round(float(concluidos["receita"].sum()) / qtd, 2) if qtd > 0 else 0.0
    return {
        "metrica": "ticket_medio",
        "valor": valor,
        "unidade": "BRL",
        "pedidos_concluidos": qtd,
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def clientes_unicos(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """Conta clientes únicos com pelo menos um pedido concluído."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"]
    valor = int(concluidos["cliente_id"].nunique())
    return {
        "metrica": "clientes_unicos",
        "valor": valor,
        "unidade": "clientes",
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def receita_media_por_cliente(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """[Melhoria] Calcula a receita média por cliente único (pedidos concluídos)."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"]
    clientes = int(concluidos["cliente_id"].nunique())
    receita = float(concluidos["receita"].sum())
    valor = round(receita / clientes, 2) if clientes > 0 else 0.0
    return {
        "metrica": "receita_media_por_cliente",
        "valor": valor,
        "unidade": "BRL/cliente",
        "clientes_unicos": clientes,
        "receita_total": round(receita, 2),
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def taxa_cancelamento(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """Calcula a taxa percentual de pedidos cancelados sobre o total de pedidos no recorte."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    total = int(base["pedido_id"].nunique())
    cancelados = int(base[base["status"] == "cancelado"]["pedido_id"].nunique())
    valor = round((cancelados / total) * 100, 2) if total > 0 else 0.0
    return {
        "metrica": "taxa_cancelamento",
        "valor_percentual": valor,
        "unidade": "%",
        "pedidos_cancelados": cancelados,
        "total_pedidos": total,
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def receita_por_mes(
    df: pd.DataFrame,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> pd.DataFrame:
    """Retorna série mensal de receita e pedidos concluídos para o gráfico do painel."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"].copy()
    if concluidos.empty:
        return pd.DataFrame(columns=["ano_mes", "receita", "pedidos"])
    mensal = (
        concluidos.groupby("ano_mes", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("ano_mes")
    )
    mensal["receita"] = mensal["receita"].round(2)
    return mensal


def top_cidades_receita(
    df: pd.DataFrame,
    top_n: int = 5,
    categoria: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
) -> dict:
    """[Melhoria] Ranking das cidades que mais geraram receita em pedidos concluídos."""
    base = _filtrar_base(df, categoria, data_inicio, data_fim)
    concluidos = base[base["status"] == "concluido"]
    n = max(1, min(int(top_n), 20))

    if concluidos.empty:
        return {
            "metrica": "top_cidades_receita",
            "top_n": n,
            "ranking": [],
            "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
        }

    agrupado = (
        concluidos.groupby("cidade", as_index=False)
        .agg(receita=("receita", "sum"), pedidos=("pedido_id", "nunique"))
        .sort_values("receita", ascending=False)
        .head(n)
    )
    agrupado["receita"] = agrupado["receita"].round(2)
    return {
        "metrica": "top_cidades_receita",
        "top_n": n,
        "ranking": agrupado.to_dict(orient="records"),
        "filtros": _filtros_aplicados(categoria, data_inicio, data_fim),
    }


def listar_categorias(df: pd.DataFrame) -> list[str]:
    """Lista as categorias disponíveis na base."""
    return sorted(df["categoria"].dropna().unique().tolist())


def intervalo_datas_disponivel(df: pd.DataFrame) -> tuple[str, str]:
    """Retorna a menor e a maior data disponíveis na base em formato YYYY-MM-DD."""
    return (
        df["data_venda"].min().strftime("%Y-%m-%d"),
        df["data_venda"].max().strftime("%Y-%m-%d"),
    )


def formatar_brl(valor: float) -> str:
    """Formata um número float no padrão monetário brasileiro (R$ 1.234,56)."""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
