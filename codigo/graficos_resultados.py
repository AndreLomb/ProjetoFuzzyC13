"""Métricas e gráficos da seção 4.10 (resultados em malha fechada).

Lê os CSVs gerados por experimentos_malha_fechada.js e:
  - calcula as métricas dos três SPs com as funções de analise_resultados.py
    (acomodação na faixa de ±2%, sobressinal e erro em regime)
  - resume os dois testes de perturbação
  - gera os gráficos usados no relatório

Uso (na raiz do repositório):
    node codigo/experimentos_malha_fechada.js
    python codigo/graficos_resultados.py
Saídas:
    dados/malha_fechada_metricas.csv
    imagens/graficos/resultado_tres_sp.png
    imagens/graficos/resultado_perturbacoes.png
"""
import pathlib, sys
import numpy as np
import matplotlib.pyplot as plt

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
from analise_resultados import ler_experimentos, segmentos, metricas  # noqa: E402

DADOS = RAIZ / "dados"
GRAFICOS = RAIZ / "imagens" / "graficos"

# ---- três set points ---------------------------------------------------
exps = ler_experimentos(DADOS / "malha_fechada_log.csv")
linhas = ["sp,T_final,erro_regime,sobressinal_pct,t_acomodacao_h,u_regime_pct"]
ms = []
for e in exps:
    i0, i1 = segmentos(e)[0]
    m = metricas(e, i0, i1)
    ms.append(m)
    linhas.append(f"{m['sp']:.0f},{m['T_final']:.3f},{m['erro']:.3f},{m['sobressinal']:.2f},"
                  f"{m['t_acom_h']:.2f},{m['u_final']:.1f}")
(DADOS / "malha_fechada_metricas.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("\n".join(linhas))

cores = ["#9ecae1", "#4292c6", "#08519c"]
fig, ax = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
for e, m, c in zip(exps, ms, cores):
    h = np.concatenate([[0], e["h"]])
    T = np.concatenate([[20.0], e["T"]])
    ax[0].plot(h, T, color=c, lw=2, label=f"SP = {m['sp']:.0f} °C")
    ax[0].axhline(m["sp"], color=c, ls="--", lw=1)
    ax[0].plot([m["t_acom_h"]], [np.interp(m["t_acom_h"], h, T)], "o", color=c, ms=5)
    ax[1].plot(e["h"], e["u"], color=c, lw=2)
ax[0].set_ylabel("temperatura da água [°C]")
ax[0].grid(alpha=.4)
ax[0].legend(fontsize=9, loc="lower right")
ax[0].set_title("Resposta aos três set points partindo de 20 °C "
                "(pontos = tempo de acomodação, faixa de ±2%)", fontsize=10)
ax[1].set_ylabel("aquecedor u [%]")
ax[1].set_ylim(-5, 105)
ax[1].grid(alpha=.4)
ax[1].set_xlabel("tempo [h]  (1 passo = 15 min)")
ax[0].set_xlim(0, 40)
fig.tight_layout()
fig.savefig(GRAFICOS / "resultado_tres_sp.png", dpi=150)
plt.close(fig)

# ---- perturbações (SP2 = 26 °C, evento no passo 120) -------------------
sala, troca = ler_experimentos(DADOS / "malha_fechada_perturbacoes.csv")
K0 = 120
for nome, e in [("sala 20 -> 16 °C", sala), ("troca de 20% da água", troca)]:
    T, u = e["T"], e["u"]
    print(f"{nome}: antes {T[K0 - 2]:.2f} °C, mínimo {T[K0 - 1:].min():.2f} °C, "
          f"final {T[-20:].mean():.2f} °C, aquecedor final {u[-20:].mean():.1f}%")

# referência sem controle: aquecedor fixo em 50%, sala a 16 °C
T_sem, sem = 26.0, []
for _ in range(240):
    T_sem = 0.95 * T_sem + 0.006 * 50 + 0.05 * 16
    sem.append(T_sem)

fig, ax = plt.subplots(2, 2, figsize=(11, 6), sharex="col", gridspec_kw={"height_ratios": [2, 1]})
for c, (e, titulo) in enumerate([(sala, "Sala esfria de 20 para 16 °C (SP2 = 26 °C)"),
                                 (troca, "Troca de 20% da água (SP2 = 26 °C)")]):
    h = e["h"]
    t0 = h[K0 - 2]
    ax[0, c].plot(h, e["T"], label="T da água")
    ax[0, c].step(h, e["sp"], where="post", color="k", ls="--", lw=1, label="SP")
    if c == 0:
        ax[0, c].plot(t0 + 0.25 * np.arange(1, 241), sem, color="tab:gray", ls=":",
                      label="sem controle (u = 50%)")
    ax[0, c].axvline(t0, color="tab:red", ls=":", lw=1)
    ax[0, c].set_title(titulo, fontsize=10)
    ax[0, c].grid(alpha=.4)
    ax[0, c].legend(fontsize=8)
    ax[0, c].set_ylabel("temperatura [°C]")
    ax[1, c].plot(h, e["u"], color="tab:red")
    ax[1, c].set_ylim(-5, 105)
    ax[1, c].grid(alpha=.4)
    ax[1, c].set_ylabel("aquecedor u [%]")
    ax[1, c].set_xlabel("tempo [h]  (1 passo = 15 min)")
fig.tight_layout()
fig.savefig(GRAFICOS / "resultado_perturbacoes.png", dpi=150)
plt.close(fig)
print("Gráficos salvos em imagens/graficos/")
