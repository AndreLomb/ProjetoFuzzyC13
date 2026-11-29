"""
Simulação da planta do aquário em malha aberta (Trabalho Final C213, Parte A).

Mesma equação do nó function do Node-RED:
    T[k] = a*T[k-1] + b*u[k] + (1-a)*Tamb

Gera:
  malha_aberta.png      resposta para u = 0, 33, 50, 67 e 100 %
  perturbacao_tamb.png  efeito de a sala esfriar de 20 para 16 °C com u fixo
e imprime a verificação da calibração.
Só usa numpy e matplotlib.
"""
import numpy as np
import matplotlib.pyplot as plt

# ---------------- parâmetros calibrados ----------------
a = 0.95            # inércia térmica
b = 0.006           # ganho do aquecedor (°C por % por passo)
TAMB = 20.0         # temperatura nominal da sala (°C)
TS_MIN = 15         # 1 passo = 15 min reais
SPS = (24.0, 26.0, 28.0)


def planta(T, u, Tamb=TAMB):
    """Um passo da planta: devolve T[k] a partir de T[k-1] e u[k]."""
    u = min(max(u, 0.0), 100.0)          # saturação física do aquecedor
    return a * T + b * u + (1 - a) * Tamb


def simular(u, passos=120, T0=TAMB, tamb=None):
    """Malha aberta com u fixo. tamb pode ser uma função do passo k."""
    T = np.zeros(passos + 1)
    T[0] = T0
    for k in range(1, passos + 1):
        Ta = tamb(k) if tamb else TAMB
        T[k] = planta(T[k - 1], u, Ta)
    return T


def regime(u, Tamb=TAMB):
    """Temperatura de equilíbrio: T_inf = Tamb + b*u/(1-a)."""
    return Tamb + b * u / (1 - a)


def u_equilibrio(sp, Tamb=TAMB):
    """Potência que mantém o set point: u = (SP - Tamb)(1-a)/b."""
    return (sp - Tamb) * (1 - a) / b


if __name__ == "__main__":
    # ---------- verificação da calibração ----------
    tau_passos = -1 / np.log(a)
    print(f"Ganho estático b/(1-a) = {b/(1-a):.3f} °C por %")
    print(f"Constante de tempo = {tau_passos:.1f} passos = {tau_passos*TS_MIN/60:.2f} h")
    print(f"Acomodação 5% (3 tau) = {3*tau_passos:.0f} passos = {3*tau_passos*TS_MIN/60:.1f} h")
    print(f"T com aquecedor a 100% = {regime(100):.1f} °C | a 0% = {regime(0):.1f} °C")
    for sp in SPS:
        print(f"SP {sp:.0f} °C -> aquecedor no equilíbrio = {u_equilibrio(sp):.1f} %")
    for Ta in (16, 18, 25):
        print(f"Tamb {Ta} °C -> u p/ 24 °C = {u_equilibrio(24, Ta):6.1f} % | "
              f"u p/ 28 °C = {u_equilibrio(28, Ta):6.1f} %")

    t_h = np.arange(121) * TS_MIN / 60

    # ---------- figura 1: malha aberta ----------
    plt.figure(figsize=(10, 5))
    for u in (0, 33.3, 50, 66.7, 100):
        plt.plot(t_h, simular(u), label=f"u = {u:.0f} %  (T∞ = {regime(u):.1f} °C)")
    for sp in SPS:
        plt.axhline(sp, color="k", ls=":", lw=0.8)
        plt.text(30.3, sp, f"SP {sp:.0f}", va="center", fontsize=8)
    plt.title("Planta do aquário em malha aberta (T0 = Tamb = 20 °C)")
    plt.xlabel("tempo [h]  (1 passo = 15 min)")
    plt.ylabel("temperatura da água [°C]")
    plt.xlim(0, 32)
    plt.grid(alpha=0.4)
    plt.legend(loc="lower right", bbox_to_anchor=(0.97, 0.06), fontsize=8)
    plt.tight_layout()
    plt.savefig("malha_aberta.png", dpi=150)

    # ---------- figura 2: perturbação na temperatura da sala ----------
    u_fix = u_equilibrio(26)                       # 50 %: equilíbrio em 26 °C
    queda = lambda k: 20.0 if k < 40 else 16.0     # sala esfria após 10 h
    T = simular(u_fix, T0=26.0, tamb=queda)
    plt.figure(figsize=(10, 4))
    plt.plot(t_h, T, label="T da água (u fixo em 50 %)")
    plt.axhline(26, color="k", ls=":", lw=0.8, label="SP2 = 26 °C")
    plt.axvline(10, color="tab:orange", ls="--", lw=1, label="sala cai de 20 para 16 °C")
    plt.title("Sem controle, a água segue a sala: cai 4 °C e estabiliza em 22 °C")
    plt.xlabel("tempo [h]")
    plt.ylabel("temperatura da água [°C]")
    plt.grid(alpha=0.4)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("perturbacao_tamb.png", dpi=150)
    print("Figuras salvas: malha_aberta.png, perturbacao_tamb.png")
