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
  ["Nada registrado.", "Nothing recorded.", "Nada registrado."], ["Guardar por", "Keep for", "Guardar por"], ["Não guardar", "Do not keep", "No guardar"], ["7 dias", "7 days", "7 días"], ["30 dias", "30 days", "30 días"], ["90 dias", "90 days", "90 días"],
  ["Guardar também as conversas, para lembrar de outros dias. Avise quem mora na casa.", "Also keep conversations, to remember other days. Tell the people in the house.", "Guardar también las conversaciones, para recordar otros días. Avisa a quienes viven en la casa."],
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
  const box = el("memoryPanel"), facts = node("section"), house = node("section"), form = node("form", "", "fields");
  box.append(facts, house);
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
        notice(err.message);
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
      acts.append(button("Editar", () => edit(f)), button("Apagar memória", () => change("/facts/" + f.id, undefined, "DELETE"), "Apagar esta memória?"));
      row.append(words, acts);
      list.append(row);
    }
    facts.replaceChildren(
      head, ...(data.broken ? [node("p", "As memórias não abrem com esta STORAGE_KEY. Restaure a chave.", "warn")] : []), form,
      data.facts.length ? list : node("p", "Nenhuma memória ainda."),
      node("p", "As pessoais só entram na conversa quando o Domus reconhece a pessoa pelo rosto ou pela voz. Quem abre este painel vê todas. Com o Gemini, as memórias vão ao Google junto com a pergunta.", "meta"),
      ...(data.facts.length ? [button("Apagar todas as memórias", () => change("/facts", undefined, "DELETE"), "Apagar todas as memórias e as conversas guardadas? Não dá para desfazer.")] : []),
    );

    const days = node("select"), talks = node("input"), keep = node("label", "Guardar também as conversas, para lembrar de outros dias. Avise quem mora na casa.", "check"), log = node("div", "", "scroll");
    days.append(...[[7, "7 dias"], [30, "30 dias"], [90, "90 dias"], [0, "Não guardar"]].map(([v, l]) => new Option(l, v)));
    days.value = data.days;
    talks.type = "checkbox";
    talks.checked = data.keep_talks;
    talks.id = "keepTalks";
    keep.prepend(talks);
    const save = async (loses) => {
      try {
        if (loses && !confirm(t("Desligar apaga o que já foi guardado. Continuar?"))) return draw();
        await change("/settings", { days: Number(days.value), keep_talks: talks.checked });
        notice("Pronto, salvo.");
      } catch (err) {
        notice(err.message);
        draw();
      }
    };
    days.onchange = () => save(days.value === "0" && data.events.length);
    talks.onchange = () => save(!talks.checked && data.talks);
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
      data.events.length ? log : node("p", "Nada registrado."), field("Guardar por", days), keep, count, wipe,
    );
  }
  document.querySelector("[data-go=memory]").addEventListener("click", () => {
    api("/memory").then((d) => ((data = d), draw())).catch((err) => notice(err.message));
  });
})();
