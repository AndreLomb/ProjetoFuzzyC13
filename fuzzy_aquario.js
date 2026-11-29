// =====================================================================
// CONTROLADOR FUZZY (Mamdani): temperatura do aquário
// Nó "function" do Node-RED  (Trabalho Final C213, Parte B)
//
// ENTRADA  msg.payload = { erro: SP - T  [°C],  delta_erro: e[k] - e[k-1]  [°C/passo] }
// SAÍDA    msg.payload = u, potência do aquecedor (número de 0 a 100 %)
//          msg.topic   = "aquario/u"
//          msg.fuzzy   = detalhes (pertinências e regras ativas), para depuração
//
// Etapas:  fuzzificar() -> inferir() -> defuzzificar()
// =====================================================================

// ---- universos de discurso ------------------------------------------
const UNIVERSO = {
    erro:  [-8, 8],        // °C
    delta: [-0.6, 0.6],    // °C por passo
    saida: [0, 100]        // % de potência
};

const TERMOS = ['NG', 'NP', 'Z', 'PP', 'PG'];

// ---- funções de pertinência: trapézio [a, b, c, d] -------------------
// sobe de a até b, vale 1 de b até c, desce de c até d.
// Triângulo = trapézio com b == c.
const MF_ERRO = {
    NG: [-8,   -8,   -3,   -0.5],
    NP: [-3,   -0.5, -0.5,  0],
    Z:  [-0.5,  0,    0,    0.5],
    PP: [ 0,    0.5,  0.5,  3],
    PG: [ 0.5,  3,    8,    8]
};
const MF_DELTA = {
    NG: [-0.6, -0.6, -0.6, -0.3],
    NP: [-0.6, -0.3, -0.3,  0],
    Z:  [-0.3,  0,    0,    0.3],
    PP: [ 0,    0.3,  0.3,  0.6],
    PG: [ 0.3,  0.6,  0.6,  0.6]
};
// saída: potência do aquecedor; Z fica no ponto de projeto (50 % mantém 26 °C)
const MF_SAIDA = {
    NG: [ 0,  0, 10, 30],
    NP: [10, 30, 30, 50],
    Z:  [30, 50, 50, 70],
    PP: [50, 70, 70, 90],
    PG: [70, 90, 100, 100]
};

// ---- base de regras: REGRAS[termo do erro][termo do delta] -----------
//            ∆e:  NG    NP    Z     PP    PG
const REGRAS = {
    NG: { NG: 'NG', NP: 'NG', Z: 'NG', PP: 'NG', PG: 'NP' },
    NP: { NG: 'NG', NP: 'NG', Z: 'NP', PP: 'Z',  PG: 'PP' },
    Z:  { NG: 'NG', NP: 'NP', Z: 'Z',  PP: 'PP', PG: 'PG' },
    PP: { NG: 'NP', NP: 'Z',  Z: 'PP', PP: 'PG', PG: 'PG' },
    PG: { NG: 'PP', NP: 'PG', Z: 'PG', PP: 'PG', PG: 'PG' }
};

// ---- funções auxiliares ----------------------------------------------
function saturar(x, min, max) {
    return Math.min(Math.max(x, min), max);
}

// grau de pertinência de x no trapézio [a, b, c, d]
function trapezio(x, [a, b, c, d]) {
    if (x >= b && x <= c) return 1;               // platô (inclui os ombros)
    if (x <= a || x >= d) return 0;               // fora do suporte
    return x < b ? (x - a) / (b - a)              // rampa de subida
                 : (d - x) / (d - c);             // rampa de descida
}

// 1) FUZZIFICAÇÃO: valor numérico -> grau em cada um dos 5 termos
function fuzzificar(valor, conjuntos, universo) {
    const x = saturar(valor, universo[0], universo[1]);
    const graus = {};
    for (const t of TERMOS) graus[t] = trapezio(x, conjuntos[t]);
    return graus;
}

// 2) INFERÊNCIA (Mamdani): E = mínimo; regras com a mesma saída = máximo.
// ativacao[t] é a altura em que o conjunto de saída t será recortado.
function inferir(grausErro, grausDelta) {
    const ativacao = { NG: 0, NP: 0, Z: 0, PP: 0, PG: 0 };
    const regrasAtivas = [];
    for (const te of TERMOS) {
        for (const td of TERMOS) {
            const w = Math.min(grausErro[te], grausDelta[td]);
            if (w > 0) {
                const ts = REGRAS[te][td];
                ativacao[ts] = Math.max(ativacao[ts], w);
                regrasAtivas.push({ erro: te, delta: td, saida: ts, grau: w });
            }
        }
    }
    return { ativacao, regrasAtivas };
}

// 3) DEFUZZIFICAÇÃO: centroide do conjunto agregado, amostrado em N pontos.
//    mu(y) = max_t( min(ativacao[t], MF_SAIDA[t](y)) )
//    u = soma(y * mu(y)) / soma(mu(y))
function defuzzificar(ativacao) {
    const [ymin, ymax] = UNIVERSO.saida;
    const N = 200;                                // passo de 0,5 %
    let numerador = 0, denominador = 0;
    for (let i = 0; i <= N; i++) {
        const y = ymin + (ymax - ymin) * i / N;
        let mu = 0;
        for (const t of TERMOS) {
            const recortado = Math.min(ativacao[t], trapezio(y, MF_SAIDA[t]));
            mu = Math.max(mu, recortado);         // agregação
        }
        numerador += y * mu;
        denominador += mu;
    }
    return denominador > 0 ? numerador / denominador : null;
}

// ---- execução do nó ---------------------------------------------------
const entrada = msg.payload || {};
const erro = entrada.erro;
const delta = entrada.delta_erro;

// entrada inválida: por segurança, desliga o aquecedor
if (!Number.isFinite(erro) || !Number.isFinite(delta)) {
    node.warn('fuzzy: esperado msg.payload = {erro, delta_erro} numéricos');
    msg.payload = 0;
    msg.topic = 'aquario/u';
    return msg;
}

const grausErro = fuzzificar(erro, MF_ERRO, UNIVERSO.erro);
const grausDelta = fuzzificar(delta, MF_DELTA, UNIVERSO.delta);
const { ativacao, regrasAtivas } = inferir(grausErro, grausDelta);
let u = defuzzificar(ativacao);
if (u === null) u = 0;
u = saturar(u, UNIVERSO.saida[0], UNIVERSO.saida[1]);

msg.fuzzy = { erro, delta_erro: delta, grausErro, grausDelta, ativacao, regrasAtivas };
msg.payload = Math.round(u * 100) / 100;
msg.topic = 'aquario/u';
node.status({ fill: 'green', shape: 'dot',
    text: `e=${erro.toFixed(2)} de=${delta.toFixed(3)} u=${msg.payload}%` });
return msg;
