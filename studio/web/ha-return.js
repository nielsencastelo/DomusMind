"use strict";
// Volta do Home Assistant: entrega o código à aba do painel, no mesmo endereço, e fecha.
{
  const back = new URLSearchParams(location.search), language = localStorage.getItem("domus_lang") || navigator.language;
  history.replaceState(null, "", location.pathname);
  const channel = new BroadcastChannel("domus-ha");
  channel.postMessage({ code: back.get("code") || "", state: back.get("state") || "" });
  channel.close();
  document.getElementById("back").textContent = language.startsWith("pt") ? "Pronto. Volte à aba do Domus."
    : language.startsWith("es") ? "Listo. Vuelve a la pestaña de Domus." : "Done. Go back to the Domus tab.";
  setTimeout(() => close(), 800);
}
