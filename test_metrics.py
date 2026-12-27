"""Testes rápidos para validar consistência entre base limpa, métricas e ferramentas."""

from src.data_prep import load_clean_data, preparar_dados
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
from src.tools import executar_ferramenta


def test_consistencia_metricas() -> None:
    preparar_dados()
    df = load_clean_data()

    assert df["pedido_id"].is_unique, "IDs de pedido devem ser únicos após limpeza"
    assert set(df["status"].unique()).issubset({"concluido", "cancelado", "pendente"})

    rec = receita_total(df)["valor"]
    ped = total_pedidos(df)["valor"]
    tkt = ticket_medio(df)["valor"]
    cli = clientes_unicos(df)["valor"]
    rec_cli = receita_media_por_cliente(df)["valor"]
    canc = taxa_cancelamento(df)["valor_percentual"]
    mensal = receita_por_mes(df)
    top_cid = top_cidades_receita(df, top_n=5)

    assert round(rec / ped, 2) == tkt, "Ticket médio deve bater com receita / pedidos"
    assert round(rec / cli, 2) == rec_cli, "Receita por cliente deve bater com receita / clientes"
    assert round(mensal["receita"].sum(), 2) == rec, "Soma mensal deve bater com receita total"
    assert 0 <= canc <= 100
    assert len(top_cid["ranking"]) == 5

    # Valida que o chat chama exatamente a mesma função
    via_tool = executar_ferramenta("calcular_receita_total", {}, df)
    assert via_tool["valor"] == rec

    via_tool_cid = executar_ferramenta("consultar_top_cidades", {"top_n": 3}, df)
    assert len(via_tool_cid["ranking"]) == 3


if __name__ == "__main__":
    test_consistencia_metricas()
    print("Todos os testes de consistência passaram!")
