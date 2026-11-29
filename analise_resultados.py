"""
Análise dos resultados em malha fechada (seção 4.10, Trabalho Final C213).

Lê o CSV gravado pelo nó "registro CSV" do Node-RED (aquario_log.csv),
separa os experimentos e calcula, para cada mudança de set point:
  - tempo de acomodação (faixa de ±2% do degrau em torno do valor final)
  - sobressinal (% do degrau)
  - erro em regime permanente (SP - valor final)
e gera um gráfico de T, SP e u para cada experimento.

Formato do CSV (um cabeçalho por experimento):
    passo,horas,sp,T,u,erro,Tamb

Uso:
    python analise_resultados.py aquario_log.csv
Saídas:
    resultado_exp1.png, resultado_exp2.png, ...   gráficos de resposta
    metricas.csv                                   tabela para o relatório
Só usa numpy e matplotlib.

Observações:
  - As métricas valem para degraus de SP. Num teste de perturbação
    (sala esfriando com o SP fixo), use o gráfico para comentar a queda
    e a recuperação; o "sobressinal" da tabela não se aplica.
  - Registre cada experimento por pelo menos ~30 h simuladas (120 passos,
    2 min no Node-RED), senão o valor final não é de regime.
"""
import sys
import numpy as np
import matplotlib.pyplot as plt

TS_H = 0.25        # 1 passo = 15 min
FAIXA = 0.02       # critério de acomodação: ±2 %


def ler_experimentos(caminho):
    """Devolve uma lista de experimentos; cada um é um dict de arrays."""
    exps, atual = [], None
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha:
                continue
            if linha.startswith("passo"):          # cabeçalho = novo experimento
                atual = []
                exps.append(atual)
                continue
            if atual is None:                        # arquivo sem cabeçalho
                atual = []
                exps.append(atual)
            c = linha.split(",")
            sp = float(c[2]) if c[2] else np.nan
            atual.append((int(c[0]), float(c[1]), sp, float(c[3]),
                          float(c[4]), float(c[6]) if len(c) > 6 and c[6] else np.nan))
    saida = []
    for e in exps:
        if len(e) < 5:
            continue
        a = np.array(e)
        saida.append(dict(passo=a[:, 0], h=a[:, 1], sp=a[:, 2], T=a[:, 3],
                          u=a[:, 4], tamb=a[:, 5]))
    return saida


def segmentos(exp):
    """Divide um experimento nos trechos em que o SP fica constante."""
    sp = exp["sp"]
    cortes = [0] + [i for i in range(1, len(sp)) if sp[i] != sp[i - 1]] + [len(sp)]
    return [(cortes[i], cortes[i + 1]) for i in range(len(cortes) - 1)
            if cortes[i + 1] - cortes[i] >= 5 and not np.isnan(sp[cortes[i]])]


def metricas(exp, i0, i1):
    """Métricas de um trecho com SP constante, de i0 até i1 (exclusivo)."""
    h, T, sp = exp["h"][i0:i1], exp["T"][i0:i1], exp["sp"][i0]
    T0 = exp["T"][i0 - 1] if i0 > 0 else T[0] - (T[1] - T[0])   # valor antes do degrau
    degrau = sp - T0
    n_final = max(3, len(T) // 10)              # último 10 % = regime
    T_final = T[-n_final:].mean()
    erro_regime = sp - T_final

    # sobressinal: quanto o pico passou do valor final, em % da variação total
    # (definição clássica; usa o valor final e não o SP porque o fuzzy PD
    # deixa erro em regime, e esse erro não é sobressinal)
    variacao = T_final - T0
    if abs(variacao) < 1e-9:
        pico, sobre = T_final, 0.0
    elif variacao > 0:
        pico = T.max()
        sobre = max(0.0, (pico - T_final) / variacao * 100)
    else:
        pico = T.min()
        sobre = max(0.0, (T_final - pico) / -variacao * 100)

    # acomodação: último instante fora da faixa de ±2 % do degrau
    banda = FAIXA * abs(degrau) if degrau else 0.05
    fora = np.where(np.abs(T - T_final) > banda)[0]
    if len(fora) == 0:
        t_acom = 0.0
    elif fora[-1] == len(T) - 1:
        t_acom = np.nan                          # não acomodou no tempo registrado
    else:
        t_acom = h[fora[-1] + 1] - (h[0] - TS_H)
    # o regime só é confiável se o trecho durar bem mais que a acomodação
    confiavel = not np.isnan(t_acom) and (h[-1] - h[0]) > 1.5 * t_acom
    return dict(sp=sp, T0=T0, degrau=degrau, T_final=T_final, erro=erro_regime,
                sobressinal=sobre, pico=pico, t_acom_h=t_acom,
                u_final=exp["u"][i0:i1][-n_final:].mean(), confiavel=confiavel)


def grafico(exp, n, segs, ms):
    fig, ax = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True,
                           gridspec_kw={"height_ratios": [2, 1]})
    ax[0].plot(exp["h"], exp["T"], label="T da água")
    ax[0].step(exp["h"], exp["sp"], where="post", color="k", ls="--", lw=1, label="SP")
    for (i0, i1), m in zip(segs, ms):
        if not np.isnan(m["t_acom_h"]):
            t = exp["h"][i0] - TS_H + m["t_acom_h"]
            ax[0].axvline(t, color="tab:green", ls=":", lw=1)
            ax[0].text(t, m["sp"], f" ts = {m['t_acom_h']:.1f} h", color="tab:green",
                       fontsize=8, va="bottom")
    ax[0].set_ylabel("temperatura [°C]")
    ax[0].set_title(f"Experimento {n}: resposta em malha fechada")
    ax[0].grid(alpha=0.4)
    ax[0].legend(fontsize=8)
    ax[1].plot(exp["h"], exp["u"], color="tab:red")
    ax[1].set_ylabel("aquecedor u [%]")
    ax[1].set_xlabel("tempo [h]  (1 passo = 15 min)")
    ax[1].set_ylim(-5, 105)
    ax[1].grid(alpha=0.4)
    fig.tight_layout()
    nome = f"resultado_exp{n}.png"
    fig.savefig(nome, dpi=150)
    plt.close(fig)
    return nome


def main(caminho):
    exps = ler_experimentos(caminho)
    if not exps:
        sys.exit("Nenhum experimento encontrado no arquivo.")
    linhas = ["experimento,sp,T_inicial,degrau,T_final,erro_regime,sobressinal_pct,"
              "t_acomodacao_h,u_regime_pct,regime_confiavel"]
    print(f"{'exp':>3} {'SP':>5} {'T0':>6} {'Tfinal':>7} {'erro':>7} {'sobre%':>7} "
          f"{'ts [h]':>7} {'u reg':>6}")
    for n, exp in enumerate(exps, 1):
        segs = segmentos(exp)
        ms = [metricas(exp, i0, i1) for i0, i1 in segs]
        for m in ms:
            ts = "não acomodou" if np.isnan(m["t_acom_h"]) else f"{m['t_acom_h']:.2f}"
            aviso = "" if m["confiavel"] else "  (registre por mais tempo)"
            print(f"{n:>3} {m['sp']:5.1f} {m['T0']:6.2f} {m['T_final']:7.3f} "
                  f"{m['erro']:7.3f} {m['sobressinal']:7.2f} {ts:>7} {m['u_final']:6.1f}{aviso}")
            linhas.append(f"{n},{m['sp']},{m['T0']:.2f},{m['degrau']:.2f},{m['T_final']:.3f},"
                          f"{m['erro']:.3f},{m['sobressinal']:.2f},{m['t_acom_h']:.2f},"
                          f"{m['u_final']:.1f},{'sim' if m['confiavel'] else 'nao'}")
        if segs:
            print(f"    gráfico: {grafico(exp, n, segs, ms)}")
    with open("metricas.csv", "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print("Tabela salva em metricas.csv")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "aquario_log.csv")
