// Testes do controlador fora do Node-RED:  node testes_fuzzy.js
// Carrega o próprio arquivo do nó function (fuzzy_aquario.js).
const fs = require('fs');
const fonte = fs.readFileSync(__dirname + '/fuzzy_aquario.js', 'utf8');
const no = new Function('msg', 'node', fonte);
const mudo = { warn() {}, status() {} };
const roda = (erro, delta_erro) => no({ payload: { erro, delta_erro } }, mudo);
const api = new Function(fonte.split('// ---- execução do nó')[0] +
    'return {fuzzificar,inferir,defuzzificar,MF_ERRO,MF_DELTA,MF_SAIDA,UNIVERSO,TERMOS,REGRAS};')();
let falhas = 0;
const confere = (ok, nome) => { console.log((ok ? 'ok     ' : 'FALHOU ') + nome); if (!ok) falhas++; };

console.log('--- entradas manuais ---');
for (const [e, d, caso] of [
    [8, 0, 'água muito fria, parada'], [8, 0.5, 'muito fria e esfriando'],
    [8, -0.5, 'muito fria, esquentando rápido'], [2, 0, 'um pouco fria'],
    [0.25, 0, 'quase no SP'], [0, 0, 'no SP e parada'], [0, -0.3, 'no SP, esquentando'],
    [0, 0.3, 'no SP, esfriando'], [-2, 0, 'um pouco quente'], [-8, -0.5, 'muito quente e esquentando']]) {
    console.log(`  e=${String(e).padStart(5)}  de=${String(d).padStart(5)}  u=${String(roda(e, d).payload).padStart(6)} %   ${caso}`);
}

console.log('--- verificações ---');
const pico = m => Object.fromEntries(api.TERMOS.map((t, i) =>
    [t, i === 0 ? m[t][0] : i === 4 ? m[t][3] : m[t][1]]));
const pe = pico(api.MF_ERRO), pd = pico(api.MF_DELTA);
let regrasOk = true;
for (const te of api.TERMOS) for (const td of api.TERMOS) {
    const r = roda(pe[te], pd[td]).fuzzy.regrasAtivas;
    if (r.length !== 1 || r[0].erro !== te || r[0].delta !== td || r[0].saida !== api.REGRAS[te][td]) regrasOk = false;
}
confere(regrasOk, 'regra a regra: no pico de cada par de termos só a regra esperada dispara (25/25)');

let cobre = true, particao = true, simetria = 0, quedas = 0, min = 100, max = 0;
const N = 160, M = 120, U = [];
for (let i = 0; i <= N; i++) {
    U.push([]);
    for (let j = 0; j <= M; j++) {
        const e = -8 + 16 * i / N, d = -0.6 + 1.2 * j / M;
        const m = roda(e, d), u = m.payload;
        if (!m.fuzzy.regrasAtivas.length) cobre = false;
        for (const g of [m.fuzzy.grausErro, m.fuzzy.grausDelta])
            if (Math.abs(Object.values(g).reduce((a, b) => a + b) - 1) > 1e-9) particao = false;
        simetria = Math.max(simetria, Math.abs(u + roda(-e, -d).payload - 100));
        min = Math.min(min, u); max = Math.max(max, u);
        U[i].push(u);
        if (i > 0) quedas = Math.max(quedas, U[i - 1][j] - u);
        if (j > 0) quedas = Math.max(quedas, U[i][j - 1] - u);
    }
}
confere(cobre, 'cobertura: toda a grade 161x121 ativa ao menos uma regra');
confere(particao, 'pertinências somam 1 em todo o universo (erro e delta)');
confere(simetria <= 0.011, `simetria u(e,de)+u(-e,-de)=100 (desvio máx. ${simetria.toFixed(3)})`);
console.log(`       maior queda de u ao aumentar e ou de: ${quedas.toFixed(3)} pontos`);
console.log(`       faixa de saída alcançada pelo centroide: ${min} a ${max} %`);
confere(roda(0, 0).payload === 50, 'u(0,0) = 50 %');
confere(roda(20, 3).payload === roda(8, 0.6).payload, 'entradas fora do universo são saturadas');
confere(no({ payload: 'x' }, mudo).payload === 0, 'entrada inválida desliga o aquecedor (u = 0)');
confere(roda(NaN, 0).payload === 0, 'NaN desliga o aquecedor (u = 0)');
console.log(falhas ? `${falhas} falha(s)` : 'todos os testes passaram');
process.exit(falhas ? 1 : 0);
