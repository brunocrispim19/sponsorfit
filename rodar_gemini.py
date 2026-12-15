import json
import math
import os
import time
from pathlib import Path
from typing import Any

import pandas as pd
from google import genai
from google.genai import types

SYSTEM_PROMPT = """
Você é um analista sênior de métricas e aderência comercial em transmissões esportivas ao vivo.
Avalie APENAS o texto da transcrição e o contexto informado, sem inventar fatos.
Se o trecho parecer apenas narração comum ou falso positivo de palavra-chave, sinalize "eh_propaganda_provavel": false.

Responda estritamente em JSON com:
- eh_propaganda_provavel: booleano (true ou false)
- estilo_entrega: "Organico_Resenha", "Contextualizado_Lance", "Leitura_Engessada" ou "Nao_Aplicavel"
- nota_naturalidade_0_a_100: inteiro de 0 a 100
- observacao_critica: 1 frase curta apontando ponto forte, ruído ou possível ambiguidade
"""

CAMPOS_OBRIGATORIOS = {
    "eh_propaganda_provavel",
    "estilo_entrega",
    "nota_naturalidade_0_a_100",
    "observacao_critica",
}


def classificar_aderencia_pos(
    eh_propaganda: bool, antes: float, durante: float, depois: float
) -> tuple[str, str]:
    if not eh_propaganda:
        return (
            "Descartado (Falso Positivo)",
            "Filtrar do relatório comercial",
        )

    delta_durante = ((durante - antes) / antes) * 100
    delta_pos = ((depois - antes) / antes) * 100

    if delta_durante >= 0 and delta_pos >= 0:
        return (
            "Alta Aderência (Retenção Positiva)",
            "Escalar formato / Argumento de renovação",
        )
    if delta_durante < 0 and delta_pos >= -1.0:
        return (
            "Fuga Temporária (Recuperou Pós-Propaganda)",
            "Encurtar duração / Testar pausa ativa",
        )
    return (
        "Baixa Aderência (Abandono Persistente)",
        "Substituir leitura fria por inserção contextual",
    )


def calcular_taxa_recuperacao(
    eh_propaganda: bool, antes: float, durante: float, depois: float
) -> tuple[float | None, str]:
    if not eh_propaganda:
        return None, "-"

    queda = antes - durante
    if queda <= 0:
        return None, "Sem queda"

    taxa = round(((depois - durante) / queda) * 100, 2)
    if taxa > 100.0:
        return taxa, f"{taxa:.1f}% (Super)"
    return taxa, f"{taxa:.1f}%"


def validar_resposta_llm(payload: dict[str, Any]) -> dict[str, Any]:
    if not CAMPOS_OBRIGATORIOS.issubset(payload.keys()):
        raise ValueError("JSON fora do schema esperado.")
    return {
        "eh_propaganda_provavel": bool(payload["eh_propaganda_provavel"]),
        "estilo_entrega": str(payload["estilo_entrega"]),
        "nota_naturalidade_0_a_100": int(payload["nota_naturalidade_0_a_100"]),
        "observacao_critica": str(payload["observacao_critica"]),
        "status_auditoria": "OK",
    }


def formatar_delta(valor: Any) -> str:
    if valor is None:
        return "-"
    numero = float(valor)
    if math.isnan(numero):
        return "-"
    return f"{numero:+.2f}%"


def avaliar_trecho(client: genai.Client, linha: pd.Series) -> dict[str, Any]:
    entrada = (
        f"ID: {linha['id_ativacao']}\n"
        f"Momento: {linha['momento_partida']} (min {linha['minuto_jogo']})\n"
        f"Formato: {linha['formato']} | Duração: {linha['duracao_seg']}s\n"
        f'Transcrição: "{linha["transcricao_fala"]}"'
    )

    dados: dict[str, Any]
    try:
        resposta = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=entrada,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        bruto: dict[str, Any] = json.loads(resposta.text or "{}")
        dados = validar_resposta_llm(bruto)
    except Exception as erro:
        dados = {
            "eh_propaganda_provavel": False,
            "estilo_entrega": "Nao_Aplicavel",
            "nota_naturalidade_0_a_100": 0,
            "observacao_critica": f"Fallback acionado: {type(erro).__name__}",
            "status_auditoria": "FALLBACK_REVISAO_HUMANA",
        }

    eh_propaganda = bool(dados["eh_propaganda_provavel"])
    antes = float(linha["audiencia_antes"])
    durante = float(linha["audiencia_durante"])
    depois = float(linha["audiencia_depois"])

    delta_durante = round(((durante - antes) / antes) * 100, 2)
    delta_pos = round(((depois - antes) / antes) * 100, 2)
    taxa_num, taxa_fmt = calcular_taxa_recuperacao(
        eh_propaganda, antes, durante, depois
    )
    diagnostico, acao = classificar_aderencia_pos(
        eh_propaganda, antes, durante, depois
    )

    dados["id_ativacao"] = str(linha["id_ativacao"])
    dados["delta_durante_pct"] = delta_durante if eh_propaganda else None
    dados["delta_pos_pct"] = delta_pos if eh_propaganda else None
    dados["taxa_recuperacao_pct"] = taxa_num
    dados["taxa_rec_display"] = taxa_fmt
    dados["diagnostico_aderencia"] = diagnostico
    dados["acao_comercial"] = acao
    return dados


def main() -> None:
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("Variável GEMINI_API_KEY não encontrada.")

    base_dir = Path(__file__).resolve().parent
    caminho_csv = base_dir / "ativacoes_teste.csv"

    client = genai.Client()
    df = pd.read_csv(caminho_csv)

    resultados: list[dict[str, Any]] = []
    for _, linha in df.iterrows():
        resultados.append(avaliar_trecho(client, linha))
        time.sleep(1.0)

    df_res = pd.merge(
        df[["id_ativacao", "marca", "momento_partida", "duracao_seg"]],
        pd.DataFrame(resultados),
        on="id_ativacao",
    )

    df_print = df_res.copy()
    df_print["delta_durante_pct"] = [
        formatar_delta(v) for v in df_print["delta_durante_pct"]
    ]
    df_print["delta_pos_pct"] = [
        formatar_delta(v) for v in df_print["delta_pos_pct"]
    ]

    colunas_print = [
        "id_ativacao",
        "marca",
        "eh_propaganda_provavel",
        "delta_durante_pct",
        "delta_pos_pct",
        "taxa_rec_display",
        "diagnostico_aderencia",
    ]
    print(df_print[colunas_print].to_string(index=False))

    validas = df_res[df_res["eh_propaganda_provavel"].astype(bool)]
    descartadas = len(df_res) - len(validas)
    print("\n--- RESUMO EXECUTIVO COMERCIAL (APENAS PROPAGANDAS VÁLIDAS) ---")
    print(
        f"Total analisado: {len(df_res)} | Válidas: {len(validas)} | "
        f"Falsos positivos filtrados: {descartadas}"
    )
    if not validas.empty:
        print(
            f"Média Delta Durante: {validas['delta_durante_pct'].mean():+.2f}% | "
            f"Média Delta Pós: {validas['delta_pos_pct'].mean():+.2f}%"
        )

    with (base_dir / "resultado_gemini.json").open("w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)

    df_res.drop(columns=["taxa_rec_display"]).to_csv(
        base_dir / "resultado_gemini.csv", index=False, encoding="utf-8-sig"
    )
    print("\nArquivos atualizados salvos com sucesso!")


if __name__ == "__main__":
    main()