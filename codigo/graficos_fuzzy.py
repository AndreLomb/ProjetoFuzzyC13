"""Gráficos da Parte B (4.5): funções de pertinência e superfície de controle.
Os parâmetros são lidos do próprio fuzzy_aquario.js (via Node), então os
gráficos sempre correspondem ao código. Não usa skfuzzy.
Uso: python graficos_fuzzy.py
"""
import json, subprocess, pathlib
import numpy as np
import matplotlib.pyplot as plt

AQUI = pathlib.Path(__file__).resolve().parent
JS = r"""
const fs=require('fs');const f=fs.readFileSync(process.argv[1],'utf8');
const api=new Function(f.split('// ---- execução do nó')[0]+'return {MF_ERRO,MF_DELTA,MF_SAIDA,UNIVERSO};')();
const no=new Function('msg','node',f), mudo={warn(){},status(){}};
const E=[...Array(81)].map((_,i)=>-8+i*0.2), D=[...Array(61)].map((_,i)=>-0.6+i*0.02);
api.E=E;api.D=D;
api.U=D.map(d=>E.map(e=>no({payload:{erro:e,delta_erro:d}},mudo).payload));
console.log(JSON.stringify(api));
"""
dados = json.loads(subprocess.check_output(["node", "-e", JS, str(AQUI / "fuzzy_aquario.js")]))
CORES = {"NG": "#1f4e9c", "NP": "#4c9ed9", "Z": "#2e8b57", "PP": "#e69f00", "PG": "#c0392b"}


def trap(x, p):
    a, b, c, d = p
    y = np.zeros_like(x)
    if b > a:
        s = (x > a) & (x < b); y[s] = (x[s] - a) / (b - a)
    if d > c:
        s = (x > c) & (x < d); y[s] = (d - x[s]) / (d - c)
    y[(x >= b) & (x <= c)] = 1
    return y


for chave, uni, nome, titulo, rotulo, marcas in [
    ("MF_ERRO", "erro", "mf_erro.png", "Entrada 1: erro e = SP − T", "erro [°C]",
     [-8, -6, -4, -3, -2, -0.5, 0, 0.5, 2, 3, 4, 6, 8]),
    ("MF_DELTA", "delta", "mf_delta_erro.png", "Entrada 2: variação do erro ∆e",
     "∆e [°C por passo]", [-0.6, -0.3, 0, 0.3, 0.6]),
    ("MF_SAIDA", "saida", "mf_saida.png", "Saída: potência do aquecedor u",
     "u [%]", [0, 10, 30, 50, 70, 90, 100])]:
    lo, hi = dados["UNIVERSO"][uni]
    x = np.linspace(lo, hi, 4001)
    fig, ax = plt.subplots(figsize=(9, 3.2))
    for t, p in dados[chave].items():
        ax.plot(x, trap(x, p), color=CORES[t], lw=2, label=t)
    ax.set(title=titulo, xlabel=rotulo, ylabel="pertinência μ", xlim=(lo, hi), ylim=(0, 1.18))
    ax.set_xticks(marcas)
    ax.grid(alpha=0.3)
    ax.legend(ncol=5, fontsize=9, loc="upper center", frameon=False)
    fig.tight_layout(); fig.savefig(AQUI / nome, dpi=150); plt.close(fig)

E, D = np.meshgrid(dados["E"], dados["D"])
fig, ax = plt.subplots(figsize=(9, 4.6))
cs = ax.contourf(E, D, np.array(dados["U"]), levels=np.arange(10, 91, 5), cmap="viridis")
fig.colorbar(cs, label="u [%]")
ax.set(title="Superfície de controle u(e, ∆e)", xlabel="erro [°C]", ylabel="∆e [°C por passo]")
fig.tight_layout(); fig.savefig(AQUI / "superficie_controle.png", dpi=150)
print("4 figuras salvas")
