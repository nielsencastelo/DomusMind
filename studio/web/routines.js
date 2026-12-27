"use strict";
// Rotinas: lista, edição, vigilância pelas câmeras deste computador e o alerta que chama até alguém responder.
const ROUTINE_WORDS = [
  ["Rotinas", "Routines", "Rutinas"], ["ROTINAS", "ROUTINES", "RUTINAS"],
  ["O que o Domus faz por você", "What Domus does for you", "Lo que Domus hace por ti"],
  ["Peça falando na Central: “fica de olho na câmera e, se meu pai sair, me chama” ou “apaga a luz todo dia às 22h”. Aqui você vê, testa e edita.", "Ask by talking in Home: “keep an eye on the camera and call me if my dad leaves” or “turn off the light every day at 10 pm”. Here you see, test and edit.", "Pídelo hablando en Inicio: “vigila la cámara y, si mi papá sale, llámame” o “apaga la luz todos los días a las 22”. Aquí ves, pruebas y editas."],
  ["Minhas rotinas", "My routines", "Mis rutinas"], ["Nova rotina", "New routine", "Nueva rutina"],
  ["Nenhuma rotina ainda.", "No routines yet.", "Todavía no hay rutinas."],
  ["ligada", "on", "activada"], ["pausada", "paused", "pausada"], ["Pausar", "Pause", "Pausar"], ["Retomar", "Resume", "Reanudar"],
  ["Testar agora", "Test now", "Probar ahora"], ["Isto dispara a rotina de verdade, com aparelhos e celular. Continuar?", "This really runs the routine, including devices and phone. Continue?", "Esto ejecuta la rutina de verdad, con aparatos y celular. ¿Continuar?"],
  ["Apagar rotina", "Delete routine", "Borrar rutina"], ["Apagar esta rotina?", "Delete this routine?", "¿Borrar esta rutina?"],
  ["Câmeras deste computador", "Cameras on this computer", "Cámaras de este equipo"],
  ["Marque as que devem vigiar. Pode ser mais de uma: o Domus junta o que todas veem, e trocar de cômodo não conta como sair. As imagens são analisadas aqui e descartadas; só a rotina de ver algo na imagem usa o modelo de visão.", "Tick the ones that should watch. It can be more than one: Domus combines what they all see, and changing rooms does not count as leaving. Images are analyzed here and discarded; only the routine that looks for something uses the vision model.", "Marca las que deben vigilar. Puede ser más de una: Domus junta lo que ven todas, y cambiar de habitación no cuenta como salir. Las imágenes se analizan aquí y se descartan; solo la rutina de ver algo en la imagen usa el modelo de visión."],
  ["Mostrar câmeras", "Show cameras", "Mostrar cámaras"], ["Nome desta câmera, como “Sala”", "Name of this camera, such as “Living room”", "Nombre de esta cámara, como “Sala”"],
  ["Começar a vigiar", "Start watching", "Empezar a vigilar"], ["Parar de vigiar", "Stop watching", "Dejar de vigilar"],
  ["Última olhada", "Last look", "Última mirada"], ["é isso", "that’s it", "es eso"], ["ainda não", "not yet", "todavía no"], ["não deu para saber", "couldn’t tell", "no se pudo saber"], ["rosto não reconhecido", "face not recognized", "rostro no reconocido"],
  ["De olho", "Watching", "Vigilando"], ["pessoa", "person", "persona"], ["pessoas", "people", "personas"], ["ninguém", "nobody", "nadie"], ["parada", "stopped", "detenida"],
  ["Deixe esta aba aberta: é ela que vê as câmeras USB. Câmeras IP, cadastradas em Visão, funcionam sem ela.", "Keep this tab open: it is what sees the USB cameras. IP cameras, added in Vision, work without it.", "Deja esta pestaña abierta: es la que ve las cámaras USB. Las cámaras IP, registradas en Visión, funcionan sin ella."],
  ["É uma ajuda, não um equipamento de segurança ou de saúde: a câmera pode falhar ou não ver a pessoa. Avise quem mora na casa que ela está ligada.", "It is a help, not safety or medical equipment: the camera may fail or miss the person. Tell the people in the house that it is on.", "Es una ayuda, no un equipo de seguridad ni de salud: la cámara puede fallar o no ver a la persona. Avisa a quienes viven en la casa que está encendida."],
  ["Ligue uma rotina de câmera para começar.", "Turn on a camera routine to start.", "Activa una rutina de cámara para empezar."],
  ["Aviso no celular", "Phone alerts", "Aviso en el celular"], ["Só no painel", "Only on the panel", "Solo en el panel"], ["Buscar celulares", "Find phones", "Buscar celulares"],
  ["Instale o aplicativo Home Assistant no celular e entre na sua conta. Depois clique em Buscar celulares. O aviso passa pelo Google ou pela Apple.", "Install the Home Assistant app on the phone and sign in. Then click Find phones. The notification goes through Google or Apple.", "Instala la aplicación Home Assistant en el celular y entra en tu cuenta. Después haz clic en Buscar celulares. El aviso pasa por Google o Apple."],
  ["Nenhum celular com o aplicativo foi encontrado.", "No phone with the app was found.", "No se encontró ningún celular con la aplicación."],
  ["Últimos avisos", "Latest alerts", "Últimos avisos"], ["Nenhum aviso.", "No alerts.", "Ningún aviso."],
  ["Quando", "When", "Cuándo"], ["Em um horário", "At a time", "A una hora"], ["Alguém sair das câmeras", "Someone leaves the cameras", "Alguien sale de las cámaras"], ["Alguém aparecer", "Someone shows up", "Alguien aparece"],
  ["Hora", "Time", "Hora"], ["Só uma vez, nesta data", "Only once, on this date", "Solo una vez, en esta fecha"], ["Dias (vazio é todo dia)", "Days (empty is every day)", "Días (vacío es todos)"],
  ["Quem", "Who", "Quién"], ["Qualquer pessoa", "Anyone", "Cualquiera"], ["Como chamar essa pessoa, como “seu pai”", "What to call this person, such as “your dad”", "Cómo llamar a esa persona, como “tu papá”"],
  ["Segundos sem ver antes de avisar", "Seconds unseen before alerting", "Segundos sin ver antes de avisar"], ["Câmeras (nenhuma marcada é todas)", "Cameras (none ticked is all)", "Cámaras (ninguna marcada es todas)"],
  ["Vale só das", "Only from", "Solo desde las"], ["até", "until", "hasta"],
  ["O que fazer", "What to do", "Qué hacer"], ["Me chamar em voz alta e na tela", "Call me out loud and on screen", "Llamarme en voz alta y en pantalla"], ["Dizer uma frase", "Say a sentence", "Decir una frase"],
  ["Mexer em um aparelho", "Switch a device", "Mover un aparato"], ["não mexer", "none", "ninguno"], ["ligar", "turn on", "encender"], ["desligar", "turn off", "apagar"],
  ["Salvar rotina", "Save routine", "Guardar rutina"], ["Nome da rotina", "Routine name", "Nombre de la rutina"], ["Rotina salva.", "Routine saved.", "Rutina guardada."],
  ["Escolha o que fazer.", "Choose what to do.", "Elige qué hacer."], ["Estou indo", "I'm on my way", "Voy para allá"],
  ["Não consegui abrir uma das câmeras. Confira a permissão e se outro programa a está usando.", "I could not open one of the cameras. Check the permission and whether another program is using it.", "No pude abrir una de las cámaras. Revisa el permiso y si otro programa la está usando."],
  ["Para reconhecer uma pessoa, cadastre o rosto dela na Central, com autorização.", "To recognize a person, register their face in Home, with their consent.", "Para reconocer a una persona, registra su rostro en Inicio, con su autorización."],
  ["Rotina não encontrada.", "Routine not found.", "Rutina no encontrada."], ["Limite de rotinas atingido.", "Routine limit reached.", "Límite de rutinas alcanzado."],
  ["As rotinas não abrem com esta STORAGE_KEY. Restaure a chave.", "Routines cannot be opened with this STORAGE_KEY. Restore the key.", "Las rutinas no se abren con esta STORAGE_KEY. Restaura la clave."],
  ["Falta o detector de pessoas. Reconstrua o Studio ou rode python people.py.", "The person detector is missing. Rebuild Studio or run python people.py.", "Falta el detector de personas. Reconstruye Studio o ejecuta python people.py."],
  ["Este rosto não está cadastrado ou o reconhecimento de rostos está desligado.", "This face is not registered or face recognition is off.", "Este rostro no está registrado o el reconocimiento está apagado."],
  ["Um aparelho desta rotina não está autorizado ou pode mover e aquecer algo. Escolha outro.", "A device in this routine is not authorized or may move or heat something. Choose another.", "Un aparato de esta rutina no está autorizado o puede mover o calentar algo. Elige otro."],
  ["Eu ver algo na imagem", "I see something in the picture", "Yo ver algo en la imagen"], ["O que a imagem precisa mostrar", "What the picture must show", "Qué debe mostrar la imagen"], ["Segundos entre uma olhada e outra", "Seconds between looks", "Segundos entre una mirada y otra"],
  ["Suas rotinas", "Your routines", "Tus rutinas"], ["Abrir a tela", "Open the screen", "Abrir la pantalla"], ["Peça falando, como “cria uma rotina”, “muda para as nove” ou “apaga essa”, ou use os botões.", "Ask by talking, such as “create a routine”, “change it to nine” or “delete that one”, or use the buttons.", "Pídelo hablando, como “crea una rutina”, “cámbiala a las nueve” o “borra esa”, o usa los botones."],
  ["Para conferir, uma imagem vai ao modelo de visão a cada olhada. Se for o Gemini, ela vai ao Google; olhar mais vezes gasta mais da sua cota.", "To check, a picture goes to the vision model at each look. With Gemini, it goes to Google; looking more often uses more of your quota.", "Para comprobarlo, una imagen va al modelo de visión en cada mirada. Con Gemini, va a Google; mirar más a menudo gasta más de tu cuota."],
  ["Para ver isso, preciso de um modelo que enxergue. Em Assistente, permita imagens no Gemini ou escolha um modelo local com visão.", "To see that, I need a model with vision. In Assistant, allow pictures in Gemini or choose a local model with vision.", "Para ver eso necesito un modelo con visión. En Asistente, permite imágenes en Gemini o elige un modelo local con visión."],
  ["Escreva o que devo dizer.", "Write what I should say.", "Escribe lo que debo decir."], ["Esta câmera não está cadastrada.", "This camera is not registered.", "Esta cámara no está registrada."],
  ["segunda", "Monday", "lunes"], ["terça", "Tuesday", "martes"], ["quarta", "Wednesday", "miércoles"], ["quinta", "Thursday", "jueves"], ["sexta", "Friday", "viernes"], ["sábado", "Saturday", "sábado"], ["domingo", "Sunday", "domingo"],
];
for (const words of ROUTINE_WORDS) if (!exact.has(words[0])) exact.set(words[0], words);
translate(document.querySelector("[data-view=routines]"));
translate(document.querySelector("[data-go=routines]"));

const routinePanel = (() => {
  const box = el("routinePanel"), listBox = node("section"), editBox = node("section"), eyesBox = node("section"), phoneBox = node("section"), logBox = node("section");
  const DAYS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"];
  let data, clock = null, eyes = new Map(), starting = false, alarm = null, lastPoll = 0, inline = null, polling = false, shown = new Set(), lead = !navigator.locks;
  box.append(listBox, editBox, eyesBox, phoneBox, logBox);
  editBox.hidden = true;
  const store = (key, value) => value === undefined ? JSON.parse(localStorage.getItem(key) || "null") : localStorage.setItem(key, JSON.stringify(value));
  const row = (...items) => { const line = node("div", "", "buttons"); line.append(...items); return line; };
  const heading = (text, ...more) => { const line = node("div", "", "line"); line.append(node("h2", text), ...more); return line; };

  function input(label, attributes = {}, value) {
    const wrap = node("label", label), field = node(attributes.options ? "select" : "input");
    for (const [k, v] of Object.entries(attributes)) if (k !== "options" && v !== false) field.setAttribute(k, v === true ? "" : v);
    if (attributes.options) field.replaceChildren(...attributes.options.map(([v, l]) => new Option(l, v)));
    if (attributes.type === "checkbox") {
      wrap.className = "check";
      field.checked = !!value;
      wrap.prepend(field);
    } else {
      if (value !== undefined && value !== null) field.value = value;
      wrap.append(field);
    }
    return [wrap, field];
  }

  // ---- lista
  async function refresh() {
    data = await api("/routines");
    draw();
  }
  function list(change, small = false) {
    const cards = node("div", "", "cards");
    for (const r of data.routines) {
      const act = async (path, body, method) => { data = await api("/routines/" + r.id + path, body, method); draw(); await sync(); };
      const c = card(r.name, r.enabled ? "ligada" : "pausada", r.enabled, [], [
        button("Editar", () => change(r)), button(r.enabled ? "Pausar" : "Retomar", () => act("/enabled", {enabled: !r.enabled})),
        ...(small ? [] : [button("Testar agora", async () => { await api("/routines/" + r.id + "/test", {}); await poll(); }, "Isto dispara a rotina de verdade, com aparelhos e celular. Continuar?")]),
        button("Apagar rotina", () => act("", undefined, "DELETE"), "Apagar esta rotina?")]);
      const text = node("p", r.text);
      text.setAttribute("translate", "no");
      c.querySelector(".line").after(text);
      if (r.trigger.event === "sees") {
        const look = node("p", "", "meta");
        look.dataset.look = r.id;
        text.after(look);
      }
      cards.append(c);
    }
    const create = button("Nova rotina", () => change());
    create.classList.add("accent");
    return [cards, create];
  }
  /** A lista dentro da conversa, logo depois da resposta. Só a última fica: as antigas mostrariam um estado que já passou. */
  async function show() {
    await refresh();
    inline?.remove();
    inline = node("section", "", "bubble routines");
    drawInline();
    el("feed").append(inline);
    const answer = inline.previousElementSibling || inline;
    el("feed").scrollTop += answer.getBoundingClientRect().top - el("feed").getBoundingClientRect().top - 8; // a resposta fica à vista, com a lista logo abaixo
  }
  function drawInline() {
    const [cards, create] = list(async r => { go("routines"); await refresh(); edit(r); }, true);
    inline.replaceChildren(node("b", "Suas rotinas"), data.routines.length ? cards : node("p", "Nenhuma rotina ainda."),
      row(create, button("Abrir a tela", () => document.querySelector("[data-go=routines]").click())),
      node("p", "Peça falando, como “cria uma rotina”, “muda para as nove” ou “apaga essa”, ou use os botões.", "meta"));
  }
  function draw() {
    const [cards, create] = list(edit);
    if (inline?.isConnected) drawInline();
    listBox.replaceChildren(heading("Minhas rotinas", create), ...(data.broken ? [node("p", "As rotinas não abrem com esta STORAGE_KEY. Restaure a chave.", "warn")] : []),
      data.routines.length ? cards : node("p", "Nenhuma rotina ainda."));
    drawLooks(Object.assign({}, ...data.watch.map(w => w.looks)));
    drawEyes();
    drawPhone();
  }

  // ---- edição
  function edit(r) {
    const t = r?.trigger || {type: "camera", event: "leaves", days: [], cameras: [], wait: 20, every: 15}, has = type => r?.actions.find(a => a.type === type);
    const [a, name] = input("Nome da rotina", {maxlength: 60, required: true}, r?.name || "");
    const [b, when] = input("Quando", {options: [["leaves", "Alguém sair das câmeras"], ["appears", "Alguém aparecer"], ["sees", "Eu ver algo na imagem"], ["time", "Em um horário"]]}, t.type === "time" ? "time" : t.event);
    const [c, at] = input("Hora", {type: "time"}, t.at), [d, date] = input("Só uma vez, nesta data", {type: "date"}, t.date);
    const days = node("div", "", "days full"), ticks = DAYS.map((day, i) => input(day, {type: "checkbox"}, t.days.includes(i)));
    days.append(node("span", "Dias (vazio é todo dia)"), ...ticks.map(x => x[0]));
    const [e, who] = input("Quem", {options: [["", "Qualquer pessoa"], ...data.people.map(p => [p.id, p.name])]}, t.who || "");
    const [f, label] = input("Como chamar essa pessoa, como “seu pai”", {maxlength: 60}, t.label);
    const [g, wait] = input("Segundos sem ver antes de avisar", {type: "number", min: 5, max: 600, required: true}, t.wait);
    const [n, what] = input("O que a imagem precisa mostrar", {maxlength: 160}, t.what);
    const [o, every] = input("Segundos entre uma olhada e outra", {type: "number", min: 5, max: 3600, required: true}, t.every || 15);
    const sends = node("p", "Para conferir, uma imagem vai ao modelo de visão a cada olhada. Se for o Gemini, ela vai ao Google; olhar mais vezes gasta mais da sua cota.", "meta full");
    const cams = node("div", "", "days full"), eyesFor = data.cameras.map(x => [x.id, ...input(x.name, {type: "checkbox"}, t.cameras.includes(x.id))]);
    cams.append(node("span", "Câmeras (nenhuma marcada é todas)"), ...eyesFor.map(x => x[1]));
    const [h, start] = input("Vale só das", {type: "time"}, r?.start), [i, end] = input("até", {type: "time"}, r?.end);
    const [j, alert] = input("Me chamar em voz alta e na tela", {type: "checkbox"}, r ? has("alert") : true);
    const [k, say] = input("Dizer uma frase", {maxlength: 200}, has("say")?.text);
    const device = has("device");
    const [l, thing] = input("Mexer em um aparelho", {options: [["", "não mexer"], ...data.devices.map(x => [x.entity_id, x.name])]}, device?.entity_id || "");
    const [m, on] = input("O que fazer", {options: [["true", "ligar"], ["false", "desligar"]]}, String(device?.on ?? true));
    const camera = [e, f, g, cams, h, i], clockOnly = [c, d, days];
    const toggle = () => {
      camera.forEach(x => (x.hidden = when.value === "time"));
      clockOnly.forEach(x => (x.hidden = when.value !== "time"));
      g.hidden = when.value !== "leaves";
      f.hidden = when.value === "time" || !who.value; // sem reconhecer o rosto, não dá para dizer que foi essa pessoa
      at.required = when.value === "time";
      n.hidden = o.hidden = sends.hidden = when.value !== "sees";
      what.required = when.value === "sees";
    };
    when.onchange = who.onchange = toggle;
    toggle();
    const form = node("form", "", "fields"), save = node("button", "Salvar rotina", "accent"), line = row(save, button("Cancelar", close));
    line.classList.add("full");
    j.classList.add("full");
    form.append(a, b, n, o, sends, c, d, days, e, f, g, cams, h, i, j, k, l, m, line);
    form.onsubmit = async event => {
      event.preventDefault();
      const actions = [...(alert.checked ? [{type: "alert"}] : []), ...(say.value.trim() ? [{type: "say", text: say.value.trim()}] : []),
        ...(thing.value ? [{type: "device", entity_id: thing.value, on: on.value === "true"}] : [])];
      // Ações a mais, criadas pela conversa, continuam.
      if (r) for (const x of r.actions) if (x.type !== "alert" && x !== has("say") && x !== device) actions.push(x);
      if (!actions.length) return notice("Escolha o que fazer.");
      const time = when.value === "time";
      const trigger = time ? {type: "time", at: at.value, date: date.value, days: date.value ? [] : ticks.flatMap((x, n) => (x[1].checked ? [n] : []))}
        : {type: "camera", event: when.value, what: when.value === "sees" ? what.value.trim() : "", who: who.value, label: who.value ? label.value.trim() || who.selectedOptions[0].text : "",
          wait: Number(wait.value), every: Number(every.value), cameras: eyesFor.filter(x => x[2].checked).map(x => x[0])};
      save.disabled = true;
      try {
        data = await api("/routines", {id: r?.id || "", name: name.value.trim(), enabled: r?.enabled ?? true, trigger, actions, zone: localZone(),
          start: !time && end.value ? start.value : "", end: !time && start.value ? end.value : ""});
        close();
        draw();
        notice("Rotina salva.");
        await sync();
      } catch (err) {
        notice(err.message);
      } finally {
        save.disabled = false;
      }
    };
    editBox.replaceChildren(node("h2", r ? r.name : "Nova rotina"), form, ...(data.people.length ? [] : [node("p", "Para reconhecer uma pessoa, cadastre o rosto dela na Central, com autorização.", "meta")]));
    editBox.hidden = false;
    editBox.scrollIntoView({block: "start"});
    name.focus();
  }
  function close() {
    editBox.hidden = true;
    editBox.replaceChildren();
  }

  // ---- câmeras deste computador
  async function digest(id) {
    const raw = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(id)));
    return "usb-" + [...raw.slice(0, 4)].map(x => x.toString(16).padStart(2, "0")).join("");
  }
  async function cameras() {
    let found = (await navigator.mediaDevices.enumerateDevices()).filter(x => x.kind === "videoinput");
    if (found.length && !found[0].label) {
      (await navigator.mediaDevices.getUserMedia({video: true})).getTracks().forEach(x => x.stop());
      found = (await navigator.mediaDevices.enumerateDevices()).filter(x => x.kind === "videoinput");
    }
    return found;
  }
  const chosen = () => store("domus_eyes") || [];
  function drawEyes() {
    const watching = eyes.size > 0, live = node("div", "", "eyes"), needs = data.routines.some(r => r.enabled && r.trigger.type === "camera");
    for (const eye of eyes.values()) {
      const c = node("div");
      eye.note = node("p", "", "meta");
      c.append(eye.video, node("strong", eye.name), eye.note);
      live.append(c);
    }
    const start = button("Começar a vigiar", () => { store("domus_watch", true); return begin(); });
    start.classList.add("accent");
    start.disabled = !needs;
    eyesBox.replaceChildren(heading("Câmeras deste computador"),
      node("p", "Marque as que devem vigiar. Pode ser mais de uma: o Domus junta o que todas veem, e trocar de cômodo não conta como sair. As imagens são analisadas aqui e descartadas; só a rotina de ver algo na imagem usa o modelo de visão."),
      pick, live, row(watching ? button("Parar de vigiar", halt) : start, button("Mostrar câmeras", choose)),
      ...(needs ? [] : [node("p", "Ligue uma rotina de câmera para começar.")]),
      node("p", "Deixe esta aba aberta: é ela que vê as câmeras USB. Câmeras IP, cadastradas em Visão, funcionam sem ela.", "meta"),
      node("p", "É uma ajuda, não um equipamento de segurança ou de saúde: a câmera pode falhar ou não ver a pessoa. Avise quem mora na casa que ela está ligada.", "warn"));
    status();
  }
  const pick = node("div");
  async function choose() {
    const found = await cameras(), old = chosen();
    pick.replaceChildren(...found.map((x, n) => {
      const mine = old.find(o => o.id === x.deviceId), line = node("div", "", "fields");
      const [a, on] = input(x.label || "Webcam", {type: "checkbox"}, mine || (!old.length && n === 0));
      const [b, name] = input("Nome desta câmera, como “Sala”", {maxlength: 60}, mine?.name || (x.label || "Webcam").replace(/ *\(.*/, "").slice(0, 60));
      const save = async () => {
        const rest = chosen().filter(o => o.id !== x.deviceId);
        store("domus_eyes", on.checked ? [...rest, {id: x.deviceId, name: name.value.trim() || "Webcam"}] : rest);
        if (eyes.size) await restart();
      };
      on.onchange = name.onchange = () => save().catch(err => notice(err.message));
      line.append(a, b);
      return line;
    }));
    if (!old.length && found[0]) store("domus_eyes", [{id: found[0].deviceId, name: (found[0].label || "Webcam").replace(/ *\(.*/, "").slice(0, 60)}]);
  }
  async function begin() {
    if (starting || eyes.size) return;
    starting = true;
    try {
      if (!chosen().length) await choose();
      for (const [n, want] of chosen().slice(0, 4).entries()) {
        let media;
        try {
          media = await navigator.mediaDevices.getUserMedia({video: {deviceId: {exact: want.id}, width: {ideal: 640}, height: {ideal: 480}, frameRate: {ideal: 8}}});
        } catch {
          notice("Não consegui abrir uma das câmeras. Confira a permissão e se outro programa a está usando.");
          continue;
        }
        const video = node("video");
        Object.assign(video, {muted: true, playsInline: true, srcObject: media});
        await video.play().catch(() => {});
        const track = media.getVideoTracks()[0];
        eyes.set(want.id, {camera: n ? await digest(want.id) : "webcam", name: want.name, video, media, track, next: 0, busy: false, state: null,
          shot: window.ImageCapture ? new ImageCapture(track) : null});
      }
      run();
    } finally {
      starting = false;
      if (data) drawEyes();
    }
  }
  function release() {
    for (const eye of eyes.values()) eye.media.getTracks().forEach(x => x.stop());
    eyes.clear();
    status();
  }
  async function halt() {
    store("domus_watch", false);
    release();
    await api("/watch/stop", {});
    drawEyes();
  }
  async function restart() {
    release();
    await begin();
  }
  // Com a aba escondida o vídeo congela na página; ImageCapture lê direto da câmera.
  async function snap(eye) {
    let source = eye.video, w = source.videoWidth, h = source.videoHeight;
    if (eye.shot && document.hidden)
      try {
        source = await eye.shot.grabFrame();
        [w, h] = [source.width, source.height];
      } catch { /* usa o vídeo */ }
    if (!w) return "";
    const canvas = document.createElement("canvas"), scale = Math.min(1, 640 / Math.max(w, h));
    canvas.width = w * scale;
    canvas.height = h * scale;
    canvas.getContext("2d").drawImage(source, 0, 0, canvas.width, canvas.height);
    source.close?.();
    return canvas.toDataURL("image/jpeg", 0.75).split(",")[1];
  }
  async function send(eye) {
    eye.busy = true;
    try {
      const image = eye.track.readyState === "live" ? await snap(eye) : "";
      if (image) {
        eye.state = await api("/watch/frame", {image, camera: eye.camera, name: eye.name});
        eye.next = Date.now() + eye.state.next * 1000;
      } else eye.next = Date.now() + 2000;
    } catch (err) {
      eye.next = Date.now() + 4000;
      if (err.code === "idle") release();
    } finally {
      eye.busy = false;
      status();
    }
  }
  /** O que a rotina viu na última olhada: sem isto, não dá para saber por que ela não avisou. */
  function drawLooks(looks) {
    for (const p of document.querySelectorAll("[data-look]")) {
      const x = looks[p.dataset.look];
      if (x) p.textContent = `${t("Última olhada")} ${new Date(x.at * 1000).toLocaleTimeString(LANG)} · ${x.camera} · ${t({yes: "é isso", no: "ainda não", unsure: "não deu para saber", missing: "rosto não reconhecido"}[x.answer])}${x.seen ? " · " + x.seen : ""}`;
    }
  }
  function status() {
    let people = 0;
    drawLooks(Object.assign({}, ...[...eyes.values()].map(eye => eye.state?.looks)));
    for (const eye of eyes.values()) {
      people += eye.state?.people || 0;
      if (eye.note) eye.note.textContent = eye.track.readyState !== "live" ? t("parada") : !eye.state ? "…" : eye.state.people ? `${eye.state.people} ${t(eye.state.people > 1 ? "pessoas" : "pessoa")}${eye.state.known.length ? " · " + eye.state.known.join(", ") : ""}` : t("ninguém");
    }
    el("watchTag").hidden = !eyes.size;
    el("watchTag").textContent = t("De olho") + (eyes.size > 1 ? " · " + eyes.size : "");
  }
  el("watchTag").onclick = () => go("routines");

  // ---- relógio, avisos e alarme
  // Com o painel aberto em várias janelas, só uma fala os avisos: a última em que a pessoa clicou. As outras mostram por escrito.
  const take = steal => navigator.locks?.request("domus_avisos", {steal}, () => (lead = true, new Promise(() => {}))).catch(() => { lead = false; void take(false); });
  addEventListener("pointerdown", () => { if (token && !lead) void take(true); }, true);
  function run() {
    if (clock) return;
    clock = new Worker("/assets/tick.js");
    clock.onmessage = () => {
      const now = Date.now();
      if (!token) return;
      for (const eye of eyes.values()) if (!eye.busy && now >= eye.next) void send(eye);
      if (now - lastPoll > 2500) void poll().catch(() => {});
    };
  }
  async function poll() {
    if (polling) return;
    polling = true;
    lastPoll = Date.now();
    try {
      const all = await api("/alerts");
      if (alarm?.items.every(i => all.find(x => x.id === i.id)?.seen)) alarm.close(); // atendido em outra janela
      const fresh = all.filter(x => !x.seen && Date.now() / 1000 - x.at < 600 && !shown.has(x.id)).reverse();
      for (const x of fresh) {
        shown.add(x.id);
        if (x.kind === "say") {
          bubble("Domus · " + t("Rotinas"), x.text);
          if (!lead) continue;
          void api("/alerts/seen", {id: x.id});
          await speak(x);
        } else if (x.kind === "lost") {
          // Câmera parada não é emergência: fica escrita e é dita uma vez, se acabou de acontecer e não há alarme nem conversa.
          bubble("Domus · " + t("Rotinas"), x.text);
          if (!lead) continue;
          void api("/alerts/seen", {id: x.id});
          if (Date.now() / 1000 - x.at < 60 && !alarm && !talking) await speak(x);
        } else ring(x);
      }
      if (document.querySelector("[data-view=routines]").hidden === false) drawLog(all);
    } finally {
      polling = false;
    }
  }
  const speak = x => x.private && !mode.voice ? (quiet(), browserVoice(x.text, true)) : say(x.text);
  // Chama em voz alta a cada 12 segundos, por até 5 minutos, até alguém responder.
  function ring(x) {
    bubble("Domus · " + t("Rotinas"), x.text);
    if (window.Notification?.permission === "granted") new Notification("Domus", {body: x.text, tag: "domus", requireInteraction: true});
    if (alarm) {
      alarm.items.push(x);
      alarm.text.textContent = alarm.items.slice(-3).map(i => i.text).join(" ");
      return;
    }
    const cover = node("div"), inner = node("div"), text = node("p", x.text), ok = node("button", "Estou indo", "accent"), title = document.title;
    cover.id = "alarm";
    cover.setAttribute("role", "alertdialog");
    cover.setAttribute("aria-label", x.text);
    text.setAttribute("translate", "no");
    inner.append(text, ok);
    cover.append(inner);
    document.body.append(cover);
    ok.focus();
    alarm = {items: [x], text, until: Date.now() + 300000};
    const mine = alarm;
    const beep = () => { if (audio) for (const [i, hz] of [880, 660, 880].entries()) { const tone = audio.createOscillator(), volume = audio.createGain(), at = audio.currentTime + i * 0.22; tone.frequency.value = hz; volume.gain.setValueAtTime(0.25, at); volume.gain.linearRampToValueAtTime(0, at + 0.2); tone.connect(volume).connect(audio.destination); tone.start(at); tone.stop(at + 0.21); } };
    (async () => {
      while (alarm === mine && Date.now() < mine.until) {
        document.title = "⚠ " + mine.items.at(-1).text;
        if (lead && (audio || navigator.userActivation?.hasBeenActive)) await soundOn().then(beep).catch(() => {});
        await pause(800);
        if (alarm === mine && lead) await speak(mine.items.at(-1)).catch(() => {});
        for (let i = 0; i < 24 && alarm === mine; i++) await pause(500);
      }
    })();
    mine.close = () => {
      alarm = null;
      if (lead) quiet();
      document.title = title;
      cover.remove();
    };
    ok.onclick = async () => {
      mine.close();
      for (const i of mine.items) await api("/alerts/seen", {id: i.id}).catch(() => {});
    };
  }
  function drawLog(all) {
    logBox.replaceChildren(node("h2", "Últimos avisos"), ...(all.length ? all.slice(0, 10).map(x => {
      const p = node("p", new Date(x.at * 1000).toLocaleString(LANG) + " · " + x.text);
      p.setAttribute("translate", "no");
      return p;
    }) : [node("p", "Nenhum aviso.")]));
  }

  // ---- celular
  let phones = null;
  function drawPhone() {
    const options = [["", "Só no painel"], ...(phones || (data.phone ? [{id: data.phone, name: data.phone.replace("mobile_app_", "")}] : [])).map(p => [p.id, p.name])];
    const [wrap, field] = input("Aviso no celular", {options}, data.phone);
    field.onchange = async () => {
      try {
        data = await api("/routines/phone", {phone: field.value});
        draw();
      } catch (err) {
        notice(err.message);
      }
    };
    phoneBox.replaceChildren(node("h2", "Aviso no celular"),
      node("p", "Instale o aplicativo Home Assistant no celular e entre na sua conta. Depois clique em Buscar celulares. O aviso passa pelo Google ou pela Apple."),
      wrap, row(button("Buscar celulares", async () => {
        phones = await api("/routines/phones");
        if (!phones.length) notice("Nenhum celular com o aplicativo foi encontrado.");
        drawPhone();
      })));
  }

  /** Alinha as câmeras com as rotinas. start: a pessoa acabou de pedir vigilância pela conversa. */
  async function sync(start = false) {
    data = await api("/routines");
    const needs = data.routines.some(r => r.enabled && r.trigger.type === "camera");
    if (data.routines.some(r => r.enabled)) run();
    if (start && needs) {
      store("domus_watch", true);
      if (window.Notification?.permission === "default") void Notification.requestPermission();
    }
    if (!needs) release();
    else if (store("domus_watch") && !eyes.size) await begin();
    if (document.querySelector("[data-view=routines]").hidden === false || inline?.isConnected) draw();
  }
  document.querySelector("[data-go=routines]").addEventListener("click", () => {
    close();
    refresh().then(poll).catch(err => notice(err.message));
  });
  window.addEventListener("pagehide", release);
  // Assim que alguém entra no painel, retoma a vigilância que estava ligada.
  new MutationObserver((_, watcher) => {
    if (el("tools").hidden) return;
    watcher.disconnect();
    void take(false);
    sync().catch(() => {});
  }).observe(el("tools"), {attributes: true, attributeFilter: ["hidden"]});
  return {sync, refresh, show};
})();
