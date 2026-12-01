// =====================================================================
// PLANTA SIMULADA: temperatura da água de um aquário de 100 L
// Nó "function" do Node-RED  (Trabalho Final C213, Parte A)
//
// Modelo discreto de 1ª ordem (material "Calibração da Planta"):
//     T[k] = a·T[k-1] + b·u[k] + (1 - a)·Tamb
//
//   T     temperatura da água (°C)              -> saída da planta
//   u     potência do aquecedor (0 a 100 %)     -> vem do controlador fuzzy
//   Tamb  temperatura do ar da sala (°C)        -> perturbação
//   a     inércia térmica (0,95)  : a água guarda 95% do estado a cada passo
//   b     ganho do aquecedor (0,006 °C por % por passo)
//
// Cada execução = 1 passo de simulação = 15 min do aquário real
// (o inject roda a cada 1 s, então a simulação é ~900x acelerada).
//
// ENTRADA  msg.payload = u (número de 0 a 100)
// SAÍDA    msg.payload = T (°C, 2 casas decimais)
//          msg.topic   = "aquario/temperatura"
//
// Estado guardado no contexto do flow:
//   flow.T     temperatura atual da água
//   flow.Tamb  temperatura da sala (pode ser alterada pelo dashboard)
// =====================================================================

// ---- parâmetros calibrados (ver seção 4.8 do relatório) -------------
const a = 0.95;      // inércia: (1-a) = fração do "desequilíbrio" trocada por passo
const b = 0.006;     // ganho: 250 W x 0,048 K/W x (1-a) / 100
const T_INICIAL = 20.0;   // água começa na temperatura da sala

// ---- leitura do estado e da perturbação -----------------------------
let T    = flow.get('T');
let Tamb = flow.get('Tamb');
if (T === undefined)    T = T_INICIAL;
if (Tamb === undefined) Tamb = 20.0;

// ---- entrada do controlador, saturada nos limites físicos ----------
let u = Number(msg.payload);
if (isNaN(u)) u = 0;
u = Math.min(Math.max(u, 0), 100);

// ---- troca parcial de água (perturbação opcional) ------------------
// se chegar msg.trocaAgua = true, 20% da água é trocada por água a Tamb
if (msg.trocaAgua === true) {
    T = 0.8 * T + 0.2 * Tamb;
}

// ---- equação da planta ---------------------------------------------
T = a * T + b * u + (1 - a) * Tamb;

// ---- guarda o estado e publica -------------------------------------
flow.set('T', T);
msg.payload = Math.round(T * 100) / 100;
msg.topic = 'aquario/temperatura';
return msg;
