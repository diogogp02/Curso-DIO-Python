"""Cliente direto para OpenRouter com suporte a chamada de ferramentas (sem framework)."""

from __future__ import annotations

import json
import os
import time
from typing import Any
import pandas as pd
import requests
from dotenv import load_dotenv

from src.metrics import intervalo_datas_disponivel, listar_categorias
from src.tools import TOOLS, executar_ferramenta

load_dotenv()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def _montar_system_prompt(df: pd.DataFrame) -> str:
    categorias = ", ".join(listar_categorias(df))
    dt_min, dt_max = intervalo_datas_disponivel(df)
    return (
        "Você é o Data Pilot, um assistente analítico de vendas em português.\n"
        "Regra absoluta: NUNCA invente, estime ou calcule números de cabeça. "
        "Sempre chame as ferramentas disponíveis para obter qualquer métrica.\n"
        "Quando receber o retorno da ferramenta, responda de forma direta e clara em português, "
        "formatando valores monetários no padrão brasileiro (R$ 1.234,56) e percentuais com vírgula.\n"
        "Se a pergunta mencionar um recorte de categoria ou período, passe os parâmetros "
        "correspondentes (categoria, data_inicio, data_fim no formato YYYY-MM-DD).\n"
        f"Contexto da base carregada: período disponível de {dt_min} a {dt_max}; "
        f"categorias disponíveis: {categorias}."
    )


def _chamar_openrouter(
    messages: list[dict[str, Any]],
    api_key: str,
    model: str,
    app_name: str,
    use_tools: bool = True,
    max_retries: int = 2,
) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-Title": app_name,
    }
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0,
    }
    if use_tools:
        payload["tools"] = TOOLS
        payload["tool_choice"] = "auto"

    ultimo_erro: Exception | None = None
    for tentativa in range(max_retries + 1):
        try:
            resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=45)
            if resp.status_code == 429 and tentativa < max_retries:
                time.sleep(1.5 * (tentativa + 1))
                continue
            if not resp.ok:
                detalhe = resp.text[:400]
                raise RuntimeError(f"Erro OpenRouter ({resp.status_code}): {detalhe}")
            return resp.json()
        except requests.RequestException as exc:
            ultimo_erro = exc
            if tentativa < max_retries:
                time.sleep(1.0)
                continue
            raise RuntimeError(f"Falha de rede ao chamar OpenRouter: {exc}") from exc

    raise RuntimeError(f"Não foi possível obter resposta do OpenRouter: {ultimo_erro}")


def responder_pergunta(
    pergunta: str,
    df: pd.DataFrame,
    historico: list[dict[str, Any]] | None = None,
    max_iteracoes: int = 3,
) -> tuple[str, list[dict[str, Any]]]:
    """Executa o loop de chamada de ferramentas via OpenRouter.

    Retorna:
        (resposta_em_texto, lista_de_chamadas_executadas)
    """
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key or api_key.startswith("coloque_sua_chave"):
        raise ValueError(
            "OPENROUTER_API_KEY não configurada. Copie .env.example para .env e adicione sua chave."
        )

    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip() or "openrouter/free"
    app_name = os.getenv("OPENROUTER_APP_NAME", "Data Pilot").strip() or "Data Pilot"

    messages: list[dict[str, Any]] = [{"role": "system", "content": _montar_system_prompt(df)}]
    for item in (historico or [])[-6:]:
        if item.get("role") in {"user", "assistant"} and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": pergunta})

    execucoes: list[dict[str, Any]] = []

    for _ in range(max_iteracoes):
        data = _chamar_openrouter(messages, api_key=api_key, model=model, app_name=app_name)
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Resposta vazia do OpenRouter. Tente novamente em instantes.")

        msg = choices[0].get("message", {})
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls:
            conteudo = (msg.get("content") or "").strip()
            if not conteudo:
                return (
                    "O modelo gratuito não retornou texto desta vez. Tente reformular ou enviar novamente.",
                    execucoes,
                )
            return conteudo, execucoes

        messages.append(
            {
                "role": "assistant",
                "content": msg.get("content") or "",
                "tool_calls": tool_calls,
            }
        )

        for call in tool_calls:
            call_id = call.get("id", "")
            func_info = call.get("function") or {}
            nome = func_info.get("name", "")
            raw_args = func_info.get("arguments") or "{}"
            try:
                argumentos = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            except json.JSONDecodeError:
                argumentos = {}

            resultado = executar_ferramenta(nome, argumentos, df)
            execucoes.append(
                {
                    "ferramenta": nome,
                    "argumentos": argumentos,
                    "resultado": resultado,
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "name": nome,
                    "content": json.dumps(resultado, ensure_ascii=False),
                }
            )

    return (
        "Limite de chamadas de ferramenta atingido. Confira o resultado bruto abaixo e tente uma pergunta mais direta.",
        execucoes,
    )
