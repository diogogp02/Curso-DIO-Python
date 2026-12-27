"""Aplicação principal Data Pilot (Streamlit + Plotly + Chat OpenRouter)."""

from __future__ import annotations

import os
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from src.agent import responder_pergunta
from src.data_prep import load_clean_data
from src.metrics import (
    clientes_unicos,
    formatar_brl,
    listar_categorias,
    receita_media_por_cliente,
    receita_por_mes,
    receita_total,
    taxa_cancelamento,
    ticket_medio,
    top_cidades_receita,
    total_pedidos,
)

load_dotenv()

st.set_page_config(
    page_title="Data Pilot | Painel de Vendas & Chat IA",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def carregar_base() -> pd.DataFrame:
    return load_clean_data()


def renderizar_painel(df: pd.DataFrame) -> None:
    st.title("Painel de Vendas")
    st.caption("Métricas de faturamento e pedidos calculadas exclusivamente sobre pedidos concluídos.")

    categorias = ["Todas"] + listar_categorias(df)
    col_f1, col_f2, col_f3 = st.columns([2, 1.5, 1.5])
    with col_f1:
        categoria_sel = st.selectbox("Categoria", categorias, index=0)
    with col_f2:
        dt_min_base = df["data_venda"].min().date()
        dt_max_base = df["data_venda"].max().date()
        data_inicio = st.date_input("Data inicial", value=dt_min_base, min_value=dt_min_base, max_value=dt_max_base)
    with col_f3:
        data_fim = st.date_input("Data final", value=dt_max_base, min_value=dt_min_base, max_value=dt_max_base)

    cat_param = None if categoria_sel == "Todas" else categoria_sel
    ini_param = data_inicio.strftime("%Y-%m-%d")
    fim_param = data_fim.strftime("%Y-%m-%d")

    if data_inicio > data_fim:
        st.warning("A data inicial não pode ser maior que a data final.")
        return

    m_receita = receita_total(df, cat_param, ini_param, fim_param)["valor"]
    m_pedidos = total_pedidos(df, cat_param, ini_param, fim_param)["valor"]
    m_ticket = ticket_medio(df, cat_param, ini_param, fim_param)["valor"]
    m_clientes = clientes_unicos(df, cat_param, ini_param, fim_param)["valor"]
    m_rec_cliente = receita_media_por_cliente(df, cat_param, ini_param, fim_param)["valor"]
    m_cancel = taxa_cancelamento(df, cat_param, ini_param, fim_param)["valor_percentual"]

    k1, k2, k3 = st.columns(3)
    k1.metric("Receita Total", formatar_brl(m_receita))
    k2.metric("Pedidos Concluídos", f"{m_pedidos:,}".replace(",", "."))
    k3.metric("Ticket Médio", formatar_brl(m_ticket))

    k4, k5, k6 = st.columns(3)
    k4.metric("Clientes Únicos", f"{m_clientes:,}".replace(",", "."))
    k5.metric("Receita Média / Cliente", formatar_brl(m_rec_cliente))
    k6.metric("Taxa de Cancelamento", f"{m_cancel:.2f}%".replace(".", ","))

    st.divider()

    g1, g2 = st.columns([1.3, 1])
    with g1:
        st.subheader("Receita por Mês")
        mensal = receita_por_mes(df, cat_param, ini_param, fim_param)
        if mensal.empty:
            st.info("Sem pedidos concluídos no filtro selecionado.")
        else:
            fig_mes = px.bar(
                mensal,
                x="ano_mes",
                y="receita",
                text_auto=".2s",
                labels={"ano_mes": "Mês", "receita": "Receita (R$)"},
                color_discrete_sequence=["#2563EB"],
            )
            fig_mes.update_layout(yaxis_tickprefix="R$ ", margin=dict(t=20, b=20))
            st.plotly_chart(fig_mes, use_container_width=True)

    with g2:
        st.subheader("Top 5 Cidades por Receita")
        top_cid = top_cidades_receita(df, top_n=5, categoria=cat_param, data_inicio=ini_param, data_fim=fim_param)
        ranking = top_cid["ranking"]
        if not ranking:
            st.info("Sem dados de cidades para o filtro selecionado.")
        else:
            df_cid = pd.DataFrame(ranking).sort_values("receita", ascending=True)
            fig_cid = px.bar(
                df_cid,
                x="receita",
                y="cidade",
                orientation="h",
                text_auto=".2s",
                labels={"cidade": "Cidade", "receita": "Receita (R$)"},
                color_discrete_sequence=["#0D9488"],
            )
            fig_cid.update_layout(xaxis_tickprefix="R$ ", margin=dict(t=20, b=20))
            st.plotly_chart(fig_cid, use_container_width=True)


def renderizar_chat(df: pd.DataFrame) -> None:
    st.title("Conversa com os Dados")
    st.caption(
        "O modelo escolhe qual ferramenta chamar; o Python calcula o valor exato e a IA apenas explica o resultado."
    )

    modelo_atual = os.getenv("OPENROUTER_MODEL", "openrouter/free")
    chave_ok = bool(os.getenv("OPENROUTER_API_KEY", "").strip()) and not os.getenv(
        "OPENROUTER_API_KEY", ""
    ).strip().startswith("coloque_sua_chave")

    with st.expander("Status da configuração OpenRouter", expanded=not chave_ok):
        st.write(f"**Modelo:** `{modelo_atual}`")
        if chave_ok:
            st.success("Chave OpenRouter carregada do arquivo .env.")
        else:
            st.warning(
                "Configure `OPENROUTER_API_KEY` no arquivo `.env` (copie de `.env.example`) para ativar o chat."
            )
        st.info(
            "Nota: o endpoint `openrouter/free` possui limites de uso e variação de velocidade. "
            "Se uma chamada falhar, tente enviar novamente."
        )

    st.markdown("**Exemplos de perguntas:**")
    st.write(
        "- *Qual foi a receita total e o ticket médio de pedidos concluídos?*\n"
        "- *Qual a receita média por cliente na categoria Eletrônicos?*\n"
        "- *Quais são as 5 cidades que mais vendem?*\n"
        "- *Qual foi a receita entre 2025-03-01 e 2025-04-30?*\n"
        "- *Qual a taxa de cancelamento geral da loja?*"
    )

    if "mensagens" not in st.session_state:
        st.session_state["mensagens"] = []

    for msg in st.session_state["mensagens"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("execucoes"):
                with st.expander("Ver ferramentas chamadas pelo modelo (auditoria)"):
                    st.json(msg["execucoes"])

    pergunta = st.chat_input("Pergunte sobre suas vendas em português...")
    if not pergunta:
        return

    st.session_state["mensagens"].append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Consultando modelo e executando cálculos em Python..."):
            try:
                resposta, execucoes = responder_pergunta(
                    pergunta=pergunta,
                    df=df,
                    historico=st.session_state["mensagens"][:-1],
                )
                st.markdown(resposta)
                if execucoes:
                    with st.expander("Ver ferramentas chamadas pelo modelo (auditoria)"):
                        st.json(execucoes)
                st.session_state["mensagens"].append(
                    {"role": "assistant", "content": resposta, "execucoes": execucoes}
                )
            except Exception as exc:
                st.error(f"Não foi possível concluir a consulta: {exc}")


def main() -> None:
    df = carregar_base()
    st.sidebar.title("Data Pilot")
    pagina = st.sidebar.radio("Menu", ["Painel de Vendas", "Conversa com os Dados"])
    st.sidebar.divider()
    st.sidebar.caption(
        f"Base carregada: **{len(df)}** pedidos únicos "
        f"({df['data_venda'].min().strftime('%d/%m/%Y')} a {df['data_venda'].max().strftime('%d/%m/%Y')})"
    )

    if pagina == "Painel de Vendas":
        renderizar_painel(df)
    else:
        renderizar_chat(df)


if __name__ == "__main__":
    main()
