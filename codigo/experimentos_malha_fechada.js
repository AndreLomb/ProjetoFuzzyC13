// Experimentos da seção 4.10 (resultados em malha fechada).
// Roda o laço de controle do fluxo final FORA do Node-RED, usando o MESMO código
// dos nós function de node-red/fluxo_completo.json:
//   Calcula erro e Δe -> Controlador fuzzy -> Satura 0–100% -> Planta do aquário
// Cada passo = 15 min do aquário. Água e sala começam a 20 °C.
//
// Uso (na raiz do repositório):  node codigo/experimentos_malha_fechada.js
// Gera: dados/malha_fechada_log.csv          (SP1, SP2 e SP3, 160 passos cada)
//       dados/malha_fechada_perturbacoes.csv (sala 20 -> 16 °C e troca de água, com SP2)
const fs = require('fs');
const path = require('path');
const RAIZ = path.join(__dirname, '..');

const nos = JSON.parse(fs.readFileSync(path.join(RAIZ, 'node-red', 'fluxo_completo.json'), 'utf8'));
const codigo = nome => nos.find(n => n.type === 'function' && n.name === nome).func;
const criaNo = nome => new Function('msg', 'flow', 'node', codigo(nome));
const calcula = criaNo('Calcula erro e Δe');
const fuzzy = criaNo('Controlador fuzzy');
const satura = criaNo('Satura 0–100%');
const planta = criaNo('Planta do aquário');
const node = { warn() {}, status() {} };

// eventos = { passo: função que altera o estado antes daquele passo }
function experimento(passos, eventos) {
    const ctx = { T: 20, Tamb: 20, sp: 26, erro_ant: undefined, trocaAgua: false };
    const flow = { get: k => ctx[k], set: (k, v) => { ctx[k] = v; } };
    const linhas = ['passo,horas,sp,T,u,erro,Tamb'];
    for (let k = 1; k <= passos; k++) {
        if (eventos[k]) eventos[k](ctx);
        let msg = calcula({}, flow, node);
        msg = fuzzy(msg, flow, node);
        msg = satura(msg, flow, node);
        msg = planta(msg, flow, node);
        linhas.push([k, (k * 0.25).toFixed(2), ctx.sp, ctx.T.toFixed(3),
                     msg.passo.u.toFixed(2), (ctx.sp - ctx.T).toFixed(3), ctx.Tamb].join(','));
    }
    return linhas.join('\n');
}

const tresSP = [24, 26, 28].map(sp => experimento(160, { 1: c => { c.sp = sp; } }));
fs.writeFileSync(path.join(RAIZ, 'dados', 'malha_fechada_log.csv'), tresSP.join('\n') + '\n');

const perturbacoes = [
    experimento(360, { 1: c => { c.sp = 26; }, 120: c => { c.Tamb = 16; } }),       // sala esfria
    experimento(220, { 1: c => { c.sp = 26; }, 120: c => { c.trocaAgua = true; } }), // troca de água
];
fs.writeFileSync(path.join(RAIZ, 'dados', 'malha_fechada_perturbacoes.csv'), perturbacoes.join('\n') + '\n');
console.log('Gerados dados/malha_fechada_log.csv e dados/malha_fechada_perturbacoes.csv');
