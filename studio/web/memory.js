"use strict";
// Memória: o que a pessoa pediu para lembrar, o que aconteceu na casa e se as conversas são guardadas.
const MEMORY_WORDS = [
  ["Memória", "Memory", "Memoria"], ["MEMÓRIA", "MEMORY", "MEMORIA"], ["O que o Domus lembra", "What Domus remembers", "Lo que Domus recuerda"],
  ["Peça falando na Central: “lembra que eu gosto da luz fraca à noite”, “esquece isso” ou “o que aconteceu ontem?”. Fica cifrado neste computador.", "Ask by talking in Home: “remember that I like dim light at night”, “forget that” or “what happened yesterday?”. It stays encrypted on this computer.", "Pídelo hablando en Inicio: “recuerda que me gusta la luz baja de noche”, “olvida eso” o “¿qué pasó ayer?”. Queda cifrado en este equipo."],
  ["Memórias", "Memories", "Recuerdos"], ["Nova memória", "New memory", "Nuevo recuerdo"], ["Nenhuma memória ainda.", "No memories yet.", "Todavía no hay recuerdos."],
  ["da casa", "household", "de la casa"], ["De quem é", "Whose it is", "De quién es"], ["Da casa", "Household", "De la casa"], ["O que lembrar", "What to remember", "Qué recordar"],
  ["Salvar memória", "Save memory", "Guardar recuerdo"], ["Memória salva.", "Memory saved.", "Recuerdo guardado."], ["Apagar memória", "Delete memory", "Borrar recuerdo"], ["Apagar esta memória?", "Delete this memory?", "¿Borrar este recuerdo?"],
  ["Apagar todas as memórias", "Delete all memories", "Borrar todos los recuerdos"], ["Apagar todas as memórias e as conversas guardadas? Não dá para desfazer.", "Delete all memories and saved conversations? This cannot be undone.", "¿Borrar todos los recuerdos y las conversaciones guardadas? No se puede deshacer."],
  ["As pessoais só entram na conversa quando o Domus reconhece a pessoa pelo rosto ou pela voz. Quem abre este painel vê todas. Com o Gemini, as memórias vão ao Google junto com a pergunta.", "Personal ones only enter the conversation when Domus recognizes the person by face or voice. Whoever opens this panel sees all of them. With Gemini, memories go to Google together with the question.", "Los personales solo entran en la conversación cuando Domus reconoce a la persona por el rostro o la voz. Quien abre este panel los ve todos. Con Gemini, los recuerdos van a Google junto con la pregunta."],
  ["O que aconteceu", "What happened", "Qué pasó"], ["Quem as câmeras viram, avisos e aparelhos ligados pelo Domus. Sem imagens. As câmeras só registram enquanto uma rotina está vigiando.", "Who the cameras saw, alerts and devices switched by Domus. No images. Cameras only record while a routine is watching.", "A quién vieron las cámaras, avisos y aparatos encendidos por Domus. Sin imágenes. Las cámaras solo registran mientras una rutina vigila."],
  ["Nada registrado.", "Nothing recorded.", "Nada registrado."], ["Guardar por", "Keep for", "Guardar por"], ["1 ano", "1 year", "1 año"], ["Para sempre", "Forever", "Para siempre"], ["30 dias", "30 days", "30 días"], ["90 dias", "90 days", "90 días"],
  ["Aprender sozinho com o que contam na conversa", "Learn on its own from what people say", "Aprender por su cuenta de lo que cuentan"],
  ["Guardar as conversas, para lembrar de outros dias", "Keep conversations, to remember other days", "Guardar las conversaciones, para recordar otros días"],
  ["Registrar o que acontece na casa", "Record what happens at home", "Registrar lo que pasa en la casa"],
  ["O que guardar", "What to keep", "Qué guardar"], ["Vale para todos que conversam por este painel: avise quem mora na casa.", "It applies to everyone who talks through this panel: tell the people in the house.", "Vale para todos los que conversan por este panel: avisa a quienes viven en la casa."],
  ["Histórico das conversas", "Conversation history", "Historial de conversaciones"],
  ["Tudo o que foi dito ao Domus e o que ele respondeu, por qualquer canal. Serve para você conferir; o Domus não usa isto para responder. Esquecer uma memória não apaga o que está aqui.", "Everything said to Domus and what it answered, through any channel. It is for you to review; Domus does not use it to answer. Forgetting a memory does not delete what is here.", "Todo lo que se dijo a Domus y lo que respondió, por cualquier canal. Sirve para que lo revises; Domus no lo usa para responder. Olvidar un recuerdo no borra lo que está aquí."],
  ["Procurar", "Search", "Buscar"], ["Dia", "Day", "Día"], ["Baixar planilha", "Download spreadsheet", "Descargar planilla"], ["Mostrar mais", "Show more", "Mostrar más"], ["Nenhuma conversa encontrada.", "No conversations found.", "No se encontraron conversaciones."],
  ["Apagar histórico", "Delete history", "Borrar historial"], ["Apagar todo o histórico das conversas? Não dá para desfazer.", "Delete the whole conversation history? This cannot be undone.", "¿Borrar todo el historial de conversaciones? No se puede deshacer."],
  ["Conversa não guardada, a pedido.", "Conversation not kept, on request.", "Conversación no guardada, a pedido."], ["com imagem", "with image", "con imagen"], ["falhou", "failed", "falló"],
  ["Registrar todo o histórico das conversas, para consulta", "Record the full conversation history, for review", "Registrar todo el historial de conversaciones, para consulta"], ["Data inválida.", "Invalid date.", "Fecha inválida."],
  ["aprendida na conversa", "learned from conversation", "aprendido en la conversación"],
  ["O banco da memória está fora do ar. Ele volta sozinho quando o Docker estiver ligado.", "The memory database is offline. It returns on its own when Docker is running.", "La base de la memoria está fuera de línea. Vuelve sola cuando Docker esté encendido."],
  ["Para apresentar alguém, mostre a pessoa à câmera e diga “essa é a Lara, minha filha”.", "To introduce someone, show the person to the camera and say “this is Lara, my daughter”.", "Para presentar a alguien, muéstralo a la cámara y di “esta es Lara, mi hija”."],
  ["Desligar apaga o que já foi guardado. Continuar?", "Turning this off deletes what was already kept. Continue?", "Desactivarlo borra lo que ya se guardó. ¿Continuar?"],
  ["Conversas guardadas:", "Saved conversations:", "Conversaciones guardadas:"], ["Apagar conversas", "Delete conversations", "Borrar conversaciones"], ["Apagar as conversas guardadas?", "Delete the saved conversations?", "¿Borrar las conversaciones guardadas?"],
  ["Apagar acontecimentos", "Delete events", "Borrar acontecimientos"], ["Apagar o registro do que aconteceu?", "Delete the record of what happened?", "¿Borrar el registro de lo que pasó?"], ["Pronto, salvo.", "Done, saved.", "Listo, guardado."],
  ["pessoa", "person", "persona"], ["pessoas", "people", "personas"],
  ["Escreva a memória em até 300 caracteres.", "Write the memory in up to 300 characters.", "Escribe el recuerdo en hasta 300 caracteres."], ["Não guardo senhas nem códigos de acesso.", "I don't keep passwords or access codes.", "No guardo contraseñas ni códigos de acceso."],
  ["Memória não encontrada.", "Memory not found.", "Recuerdo no encontrado."], ["Limite de memórias atingido. Apague alguma antes.", "Memory limit reached. Delete one first.", "Límite de recuerdos alcanzado. Borra alguno antes."],
  ["As memórias não abrem com esta STORAGE_KEY. Restaure a chave.", "Memories cannot be opened with this STORAGE_KEY. Restore the key.", "Los recuerdos no se abren con esta STORAGE_KEY. Restaura la clave."],
];
for (const words of MEMORY_WORDS) if (!exact.has(words[0])) exact.set(words[0], words);
translate(document.querySelector("[data-view=memory]"));
translate(document.querySelector("[data-go=memory]"));

(() => {
  const box = el("memoryPanel"), facts = node("section"), house = node("section"), past = node("section"), form = node("form", "", "fields");
  box.append(facts, house, past);
  let data, editing = "";
  const said = (tag, text, cls = "") => {
    const x = node(tag, text, cls);
    x.setAttribute("translate", "no"); // texto da pessoa, não da tela
    return x;
  };
  const field = (label, input) => {
    const wrap = node("label", label);
    wrap.append(input);
    return wrap;
  };
  const change = async (path, body, method) => {
    data = await api("/memory" + path, body, method);
    draw();
  };
  const time = (s) => new Date(s * 1000).toLocaleString(LANG, { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const hour = (s) => new Date(s * 1000).toLocaleTimeString(LANG, { hour: "2-digit", minute: "2-digit" });

  function edit(fact) {
    const text = node("input"), who = node("select"), save = node("button", "Salvar memória", "accent"), line = node("div", "", "buttons full");
    editing = fact?.id || "";
    text.maxLength = 300;
    text.required = true;
    text.value = fact?.text || "";
    who.append(new Option("Da casa", ""), ...data.people.map((p) => new Option(p, p)));
    who.value = fact?.person || "";
    line.append(save, button("Cancelar", () => (form.hidden = true)));
    form.replaceChildren(field("O que lembrar", text), field("De quem é", who), line);
    form.hidden = false;
    form.onsubmit = async (e) => {
      e.preventDefault();
      save.disabled = true;
      try {
        await change("/facts", { id: editing, text: text.value, person: who.value });
        notice("Memória salva.");
      } catch (err) {
        notice(err);
      } finally {
        save.disabled = false;
      }
    };
    text.focus();
  }

  function draw() {
    const head = node("div", "", "line"), add = button("Nova memória", () => edit()), list = node("div", "", "memories");
    add.classList.add("accent");
    head.append(node("h2", "Memórias"), add);
    form.hidden = true;
    for (const f of data.facts) {
      const row = node("div", "", "line"), words = node("div"), acts = node("div", "", "buttons");
      words.append(said("p", f.text), f.person ? said("small", f.person) : node("small", "da casa"));
      if (f.learned) words.append(" · ", node("small", "aprendida na conversa"));
      const [shown, more] = splitActions([button("Editar", () => edit(f)), button("Apagar memória", () => change("/facts/" + f.id, undefined, "DELETE"), "Apagar esta memória?")], f.text);
      acts.append(...shown, more);
      row.append(words, acts);
      list.append(row);
    }
    facts.replaceChildren(
      head, ...(data.broken ? [node("p", "As memórias não abrem com esta STORAGE_KEY. Restaure a chave.", "warn")] : data.ready ? [] : [node("p", "O banco da memória está fora do ar. Ele volta sozinho quando o Docker estiver ligado.", "warn")]), form,
      data.facts.length ? list : node("p", "Nenhuma memória ainda.", "empty"),
      node("p", "Para apresentar alguém, mostre a pessoa à câmera e diga “essa é a Lara, minha filha”.", "meta"),
      node("p", "As pessoais só entram na conversa quando o Domus reconhece a pessoa pelo rosto ou pela voz. Quem abre este painel vê todas. Com o Gemini, as memórias vão ao Google junto com a pergunta.", "meta"),
      ...(data.facts.length ? [button("Apagar todas as memórias", () => change("/facts", undefined, "DELETE"), "Apagar todas as memórias e as conversas guardadas? Não dá para desfazer.")] : []),
    );

    const days = node("select"), log = node("div", "", "scroll"), rules = node("div", "", "fields");
    days.append(...[[30, "30 dias"], [90, "90 dias"], [365, "1 ano"], [-1, "Para sempre"]].map(([v, l]) => new Option(l, v)));
    days.value = data.days;
    const switches = {};
    const save = async (loses) => {
      try {
        if (loses && !(await confirmBox("Desligar apaga o que já foi guardado. Continuar?", { title: "Desligar", yes: "Desligar", danger: true }))) return draw();
        const on = Object.fromEntries(Object.entries(switches).map(([k, x]) => [k, x.checked]));
        await change("/settings", { days: Number(days.value), ...on });
        notice("Pronto, salvo.");
      } catch (err) {
        notice(err);
        draw();
      }
    };
    days.onchange = () => save();
    const kept = { learn: 0, keep_talks: data.talks, keep_log: data.logs, keep_events: data.events.length };
    for (const [key, label] of [["learn", "Aprender sozinho com o que contam na conversa"], ["keep_talks", "Guardar as conversas, para lembrar de outros dias"], ["keep_log", "Registrar todo o histórico das conversas, para consulta"], ["keep_events", "Registrar o que acontece na casa"]]) {
      const input = (switches[key] = node("input")), row = node("label", label, "check full");
      input.type = "checkbox";
      input.id = key;
      input.checked = data[key];
      input.onchange = () => save(!input.checked && kept[key]);
      row.prepend(input);
      rules.append(row);
    }
    rules.append(field("Guardar por", days));
    for (const e of data.events) {
      const text = e.kind === "visit" ? `${e.camera}: ${e.people} ${t(e.people > 1 ? "pessoas" : "pessoa")}${e.who.length ? " · " + e.who.join(", ") : ""}` : e.text;
      log.append(said("p", `${time(e.at)}${e.end - e.at > 59 ? "–" + hour(e.end) : ""} · ${text}`));
    }
    const count = node("p", "", "meta");
    count.textContent = t("Conversas guardadas:") + " " + data.talks;
    const wipe = node("div", "", "buttons");
    if (data.events.length) wipe.append(button("Apagar acontecimentos", () => change("/events", undefined, "DELETE"), "Apagar o registro do que aconteceu?"));
    if (data.talks) wipe.append(button("Apagar conversas", () => change("/talks", undefined, "DELETE"), "Apagar as conversas guardadas?"));
    house.replaceChildren(
      node("h2", "O que aconteceu"), node("p", "Quem as câmeras viram, avisos e aparelhos ligados pelo Domus. Sem imagens. As câmeras só registram enquanto uma rotina está vigiando."),
      data.events.length ? log : node("p", "Nada registrado.", "empty"),
      node("h2", "O que guardar"), rules, node("p", "Vale para todos que conversam por este painel: avise quem mora na casa.", "meta"), count, wipe,
    );
  }
  // Histórico completo, para conferir os diálogos.
  const find = node("input"), day = node("input"), list = node("div", "", "memories"), more = button("Mostrar mais", () => load(true)), search = node("form", "", "fields");
  find.type = "search";
  find.maxLength = 100;
  find.id = "logFind";
  day.type = "date";
  let last = 0;
  const query = (extra = {}) => new URLSearchParams({ find: find.value, day: day.value, zone: Intl.DateTimeFormat().resolvedOptions().timeZone, ...extra });
  async function load(next) {
    const d = await api("/memory/log?" + query(next ? { before: last } : {}));
    if (!next) list.replaceChildren();
    for (const x of d.items) {
      const row = node("article"), head = node("small");
      const tags = [new Date(x.at * 1000).toLocaleString(LANG), t(x.channel), x.person, x.model, x.seconds ? x.seconds + " s" : "", x.image ? t("com imagem") : "", x.failed ? t("falhou") : ""];
      head.textContent = tags.filter(Boolean).join(" · ");
      head.setAttribute("translate", "no");
      row.append(head);
      if (x.hidden) row.append(node("p", "Conversa não guardada, a pedido."));
      if (x.q) row.append(said("p", x.q, "asked"));
      if (x.a) row.append(said("p", x.a));
      list.append(row);
      last = x.at;
    }
    if (!list.children.length) list.append(node("p", "Nenhuma conversa encontrada.", "empty"));
    more.hidden = !d.more;
  }
  search.append(field("Procurar", find), field("Dia", day), node("button", "Procurar", "accent"));
  search.onsubmit = (e) => {
    e.preventDefault();
    load().catch((err) => notice(err));
  };
  const acts = node("div", "", "buttons");
  acts.append(more, button("Baixar planilha", async () => {
    const res = await fetch("/memory/log.csv?" + query(), { headers: { Authorization: "Bearer " + token } });
    if (!res.ok) throw Error(t("Serviço indisponível"));
    const a = node("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = "domus-conversas.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }), button("Apagar histórico", async () => {
    await change("/log", undefined, "DELETE");
    await load();
  }, "Apagar todo o histórico das conversas? Não dá para desfazer."));
  more.hidden = true;
  past.append(node("h2", "Histórico das conversas"), node("p", "Tudo o que foi dito ao Domus e o que ele respondeu, por qualquer canal. Serve para você conferir; o Domus não usa isto para responder. Esquecer uma memória não apaga o que está aqui."), search, list, acts);

  document.querySelector("[data-go=memory]").addEventListener("click", () => {
    api("/memory").then((d) => ((data = d), draw(), d.ready && load())).catch((err) => notice(err));
  });
})();
