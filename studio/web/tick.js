"use strict";
// Relógio em segundo plano: o navegador atrasa os da página quando a aba está escondida, e a vigilância não pode parar.
setInterval(() => postMessage(0), 250);
