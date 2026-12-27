"""Camada de preparação e carregamento de dados do Data Pilot."""

from __future__ import annotations

import unicodedata
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "sales.csv"
CLEAN_DATA_PATH = BASE_DIR / "data" / "processed" / "sales_clean.csv"

REQUIRED_COLUMNS = {
    "pedido_id",
    "data_venda",
    "cliente_id",
    "categoria",
    "produto",
    "quantidade",
    "preco_unitario",
    "cidade",
    "status",
}


def _normalizar_texto(valor: str) -> str:
    """Remove acentos, espaços extras e converte para minúsculas."""
    texto = str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(texto.split())


def _padronizar_status(valor: str) -> str:
    """Padroniza variações de status para concluido, cancelado ou pendente."""
    norm = _normalizar_texto(valor)
    if norm in {"concluido", "concluida", "finalizado", "pago", "completed", "done"}:
        return "concluido"
    if norm in {"cancelado", "cancelada", "cancelled", "canceled", "estornado"}:
        return "cancelado"
    if norm in {"pendente", "em andamento", "processando", "pending"}:
        return "pendente"
    return norm


def _converter_datas(serie: pd.Series) -> pd.Series:
    """Converte datas aceitando tanto YYYY-MM-DD quanto DD/MM/YYYY."""
    texto = serie.astype(str).str.strip()
    datas_iso = pd.to_datetime(texto, format="%Y-%m-%d", errors="coerce")
    datas_br = pd.to_datetime(texto, format="%d/%m/%Y", errors="coerce")
    datas = datas_iso.fillna(datas_br)
    mask_restante = datas.isna()
    if mask_restante.any():
        datas.loc[mask_restante] = pd.to_datetime(
            texto.loc[mask_restante], dayfirst=True, errors="coerce"
        )
    return datas


def preparar_dados(
    raw_path: Path = RAW_DATA_PATH,
    output_path: Path = CLEAN_DATA_PATH,
) -> pd.DataFrame:
    """Lê o CSV bruto, limpa os dados, cria a coluna receita e salva no formato pt-BR (; e ,)."""
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Arquivo bruto não encontrado em {raw_path}. "
            "Coloque seu sales.csv em data/raw/sales.csv."
        )

    # Detecta separador caso o sales.csv original use ';' ou ','
    primeira_linha = raw_path.read_text(encoding="utf-8").splitlines()[0]
    sep = ";" if primeira_linha.count(";") > primeira_linha.count(",") else ","
    df = pd.read_csv(raw_path, sep=sep, encoding="utf-8")
    df.columns = [c.strip().lower() for c in df.columns]

    faltantes = REQUIRED_COLUMNS - set(df.columns)
    if faltantes:
        raise ValueError(
            f"Colunas obrigatórias ausentes em {raw_path.name}: {sorted(faltantes)}. "
            "Ajuste o mapeamento em src/data_prep.py se o seu CSV usar nomes diferentes."
        )

    df = df.copy()
    df["pedido_id"] = df["pedido_id"].astype(str).str.strip()
    df["cliente_id"] = df["cliente_id"].astype(str).str.strip()
    df["categoria"] = df["categoria"].astype(str).str.strip()
    df["produto"] = df["produto"].astype(str).str.strip()
    df["cidade"] = df["cidade"].astype(str).str.strip()

    df["data_venda"] = _converter_datas(df["data_venda"])
    df["status"] = df["status"].apply(_padronizar_status)

    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    preco_texto = df["preco_unitario"].astype(str).str.strip().str.replace(",", ".", regex=False)
    df["preco_unitario"] = pd.to_numeric(preco_texto, errors="coerce")

    # Remove linhas inválidas e duplicadas (mesmo pedido_id)
    df = df.dropna(subset=["pedido_id", "data_venda", "quantidade", "preco_unitario"])
    df = df.drop_duplicates(subset=["pedido_id"], keep="first")

    df["quantidade"] = df["quantidade"].astype(int)
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    df["ano_mes"] = df["data_venda"].dt.to_period("M").astype(str)

    df = df.sort_values(["data_venda", "pedido_id"]).reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, sep=";", decimal=",", index=False, encoding="utf-8")
    return df


def load_clean_data(clean_path: Path = CLEAN_DATA_PATH) -> pd.DataFrame:
    """Lê o arquivo limpo usando ';' como separador e ',' como decimal."""
    if not clean_path.exists():
        preparar_dados(output_path=clean_path)

    df = pd.read_csv(
        clean_path,
        sep=";",
        decimal=",",
        encoding="utf-8",
    )
    df["data_venda"] = pd.to_datetime(df["data_venda"], errors="coerce")
    df["receita"] = pd.to_numeric(df["receita"], errors="coerce")
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce")
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce").astype(int)
    return df


if __name__ == "__main__":
    dados = preparar_dados()
    print(f"Base limpa salva em: {CLEAN_DATA_PATH}")
    print(f"Linhas válidas únicas: {len(dados)}")
    print(f"Período: {dados['data_venda'].min().date()} a {dados['data_venda'].max().date()}")
    print("Distribuição de status:")
    print(dados["status"].value_counts().to_string())
