import sys
import pandas as pd
from rodar_gemini import calcular_taxa_recuperacao, classificar_aderencia_pos

CSV = "ativacoes_teste.csv"

# id: (eh_propaganda, Δdurante %, Δpós %, taxa de recuperação exibida, diagnóstico)
ESPERADOS = {
    "A01": (False, None, None, "-", "Descartado (Falso Positivo)"),
    "A02": (False, None, None, "-", "Descartado (Falso Positivo)"),
    "A03": (True, -8.44, -4.89, "42.1%", "Baixa Aderência (Abandono Persistente)"),
    "A04": (True, -14.13, -9.78, "30.8%", "Baixa Aderência (Abandono Persistente)"),
    "A05": (True, 5.71, 7.14, "Sem queda", "Alta Aderência (Retenção Positiva)"),
    "A06": (True, -0.78, 0.39, "150.0% (Super)", "Fuga Temporária (Recuperou Pós-Propaganda)"),
}


def variacao_pct(valor: float, antes: float) -> float:
    """Réplica da fórmula do código: round(((valor - antes) / antes) * 100, 2)."""
    return round(((valor - antes) / antes) * 100, 2)


def igual(obtido: float | None, esperado: float | None) -> bool:
    if esperado is None or obtido is None:
        return obtido is esperado
    return abs(obtido - esperado) <= 0.005


try:
    df = pd.read_csv(CSV).set_index("id_ativacao")
except FileNotFoundError:
    sys.exit(f"Não achei {CSV} nesta pasta. Rode o script na pasta do projeto.")

print("=== VERIFICAÇÃO DAS MÉTRICAS (rodada 1) ===\n")
ok_total = 0

for id_at, (eh, exp_dur, exp_pos, exp_taxa, exp_diag) in ESPERADOS.items():
    antes = float(str(df.at[id_at, "audiencia_antes"]))
    durante = float(str(df.at[id_at, "audiencia_durante"]))
    depois = float(str(df.at[id_at, "audiencia_depois"]))

    d_dur = variacao_pct(durante, antes) if eh else None
    d_pos = variacao_pct(depois, antes) if eh else None
    _, taxa_fmt = calcular_taxa_recuperacao(eh, antes, durante, depois)
    diag, _ = classificar_aderencia_pos(eh, antes, durante, depois)

    falhas = []
    if not igual(d_dur, exp_dur):
        falhas.append(f"Δdurante {d_dur} != {exp_dur}")
    if not igual(d_pos, exp_pos):
        falhas.append(f"Δpós {d_pos} != {exp_pos}")
    if taxa_fmt != exp_taxa:
        falhas.append(f"taxa '{taxa_fmt}' != '{exp_taxa}'")
    if diag != exp_diag:
        falhas.append(f"diagnóstico '{diag}' != '{exp_diag}'")

    if falhas:
        print(f"[FAIL] {id_at} | " + " | ".join(falhas))
    else:
        ok_total += 1
        print(f"[PASS] {id_at} | Δdur={d_dur} | Δpós={d_pos} | Rec={taxa_fmt} | {diag}")

n = len(ESPERADOS)
print(f"\n{ok_total}/{n} casos passaram.")
if ok_total == n:
    print("Todas as métricas conferem com os valores esperados (calculados à mão).")
else:
    print("Há divergências: confira as linhas [FAIL] acima.")
    sys.exit(1)