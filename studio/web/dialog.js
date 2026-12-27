"use strict";
// Janelas do painel: confirmação, texto curto, formulário e menu de ações. Substituem confirm() e prompt() do navegador.

/** Mostra a janela e resolve com o valor do botão usado: "yes", ou "" para cancelar, Esc e clique fora. */
function openDialog(box) {
  return new Promise((done) => {
    const from = document.activeElement;
    box.returnValue = "";
    let pressed = false; // arrastar uma seleção de dentro para fora não fecha
    box.onpointerdown = (e) => (pressed = e.target === box);
    box.onclick = (e) => {
      if (e.target === box && pressed) box.close(""); // sem devolver valor: "false" cancelaria o envio do formulário
    };
    box.onclose = () => {
      done(box.returnValue);
      if (from?.isConnected && from.checkVisibility?.()) from.focus();
    };
    box.showModal();
  });
}
function dialogBox(title, body, yes, danger) {
  const box = document.createElement("dialog"), form = document.createElement("form"), head = document.createElement("h2"),
    foot = document.createElement("div"), no = document.createElement("button"), ok = document.createElement("button");
  box.className = "ask" + (danger ? " risky" : "");
  form.method = "dialog";
  head.id = "askTitle";
  head.textContent = title;
  box.setAttribute("aria-labelledby", head.id);
  no.type = "button";
  no.textContent = "Cancelar";
  no.onclick = () => box.close("");
  ok.value = "yes";
  ok.id = "askYes";
  ok.textContent = yes;
  ok.className = danger ? "danger solid" : "accent";
  foot.className = "foot";
  foot.append(no, ok);
  form.append(head, ...body, foot);
  box.append(form);
  document.body.append(box);
  // Ao apagar, o foco começa em Cancelar: um Enter distraído não remove nada.
  (danger ? no : box.querySelector("input") || ok).autofocus = true;
  return box;
}
async function confirmBox(text, { title = "Confirmar", yes = "Continuar", danger = false } = {}) {
  // Ao apagar, a própria pergunta é o título. O texto pode trazer o nome dado pela pessoa: traduz a frase aqui e não mexe mais.
  const asked = danger && /^(Excluir|Apagar|Retirar|Remover|Revogar)/.test(text) && /^(.*?\?)\s*(.*)$/.exec(t(text));
  const p = document.createElement("p"), body = asked && !asked[2] ? [] : [p];
  p.textContent = asked ? asked[2] : t(text);
  p.setAttribute("translate", "no");
  if (danger && !/desfazer|definitivamente/.test(text)) {
    const more = document.createElement("p");
    more.className = "meta";
    more.textContent = "Esta ação não pode ser desfeita.";
    body.push(more);
  }
  const box = dialogBox(asked ? asked[1] : title, body, yes, danger);
  if (asked) box.querySelector("h2").setAttribute("translate", "no");
  const answer = await openDialog(box);
  box.remove();
  return answer === "yes";
}
/** Pede um texto curto. Devolve o texto, ou "" se a pessoa cancelar. */
async function promptBox(label, value, { title = label, yes = "Salvar", max = 40 } = {}) {
  const wrap = document.createElement("label"), input = document.createElement("input");
  wrap.textContent = label;
  Object.assign(input, { value, maxLength: max, required: true, id: "askText", autocomplete: "off" });
  wrap.append(input);
  const box = dialogBox(title, [wrap], yes, false);
  const wait = openDialog(box);
  input.select();
  const answer = await wait;
  box.remove();
  return answer === "yes" ? input.value.trim() : "";
}
// Janelas que já estão no HTML: o X e o Cancelar fecham.
for (const b of document.querySelectorAll("dialog [data-close]")) b.onclick = () => b.closest("dialog").close("");

/** Botão "⋯" com as ações menos usadas e as que apagam. Fecha com Esc ou clique fora. */
function moreMenu(items, name = "") {
  const wrap = document.createElement("span"), go = document.createElement("button"), list = document.createElement("div");
  wrap.className = "more";
  go.type = "button";
  go.className = "quiet";
  go.dataset.icon = "more";
  go.setAttribute("aria-label", t("Mais ações") + (name ? ": " + name : ""));
  go.setAttribute("aria-haspopup", "menu");
  go.setAttribute("aria-expanded", "false");
  list.className = "menu";
  list.popover = "auto";
  list.setAttribute("role", "menu");
  for (const item of items) {
    item.setAttribute("role", "menuitem");
    item.addEventListener("click", () => list.hidePopover(), true); // antes da ação, que pode abrir uma janela
  }
  list.append(...items);
  go.popoverTargetElement = list;
  const close = () => list.hidePopover();
  list.addEventListener("toggle", (e) => {
    const open = e.newState === "open";
    go.setAttribute("aria-expanded", String(open));
    for (const type of ["scroll", "resize"]) (open ? addEventListener : removeEventListener)(type, close, { capture: true });
    if (!open) return;
    const a = go.getBoundingClientRect(), b = list.getBoundingClientRect(), below = a.bottom + 6;
    list.style.left = Math.max(8, Math.min(a.right - b.width, innerWidth - b.width - 8)) + "px";
    list.style.top = (below + b.height > innerHeight - 8 ? Math.max(8, a.top - b.height - 6) : below) + "px";
    items[0]?.focus({ preventScroll: true });
  });
  list.onkeydown = (e) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key], usable = items.filter((x) => !x.disabled);
    if (!step || !usable.length) return;
    e.preventDefault();
    usable[(usable.indexOf(document.activeElement) + step + usable.length) % usable.length].focus();
  };
  wrap.append(go, list);
  return wrap;
}
/** Separa as ações: até duas à vista; as outras e as que apagam vão para o "⋯". */
function splitActions(buttons, name) {
  const risky = buttons.filter((b) => b.classList.contains("danger")), safe = buttons.filter((b) => !risky.includes(b));
  const hidden = [...safe.slice(2), ...risky];
  return [safe.slice(0, 2), hidden.length ? moreMenu(hidden, name) : null];
}
