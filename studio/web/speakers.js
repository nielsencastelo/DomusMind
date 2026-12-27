"use strict";
const voicePanel = (() => {
  const $ = key => el("voice" + key);
  const consent = $("Consent"), form = $("Form");
  const PHRASES = ["Hoje de manhã eu fiz o café, abri a janela da cozinha e molhei as plantas do quintal.",
    "No fim de semana, gosto de caminhar no parque, ouvir música e almoçar com a família.",
    "O trem partiu às nove e quinze, passou por três cidades e chegou antes da chuva.",
    "Já pode salvar. Se quiser, leia mais uma: a loja da esquina vende pão, queijo, frutas e flores.",
    "Já pode salvar. Se quiser, leia a última: amanhã vou consertar a bicicleta e visitar um amigo.", "Salve o cadastro."];
  let version = 0, data, editingId = "", samples = [], pending = false, listening = false;
  const status = message => $("Status").textContent = message;

  function discard() {
    version++;
    pending = false;
    if (listening) closeMic();
    listening = false;
    form.hidden = true;
    samples = [];
    editingId = "";
    form.reset();
    $("Settings").inert = false;
    status("");
  }
  function leave() {
    discard();
    comeBack = false;
    data = null;
    $("List").replaceChildren();
    $("Settings").hidden = $("Retry").hidden = true;
  }
  function progress() {
    const n = samples.length, ready = !pending && consent.checked && !!$("Name").value.trim();
    $("Count").textContent = n + " / " + data.max_samples;
    $("Phrase").textContent = PHRASES[n];
    $("Record").disabled = !ready || n >= data.max_samples;
    $("Save").disabled = !ready || n < data.min_samples;
    $("Name").readOnly = pending;
  }
  function begin(person) {
    discard();
    editingId = person?.id || "";
    $("Name").value = person?.name || "";
    $("Settings").hidden = true;
    form.hidden = false;
    $("Sent").hidden = !data.cloud_name;
    progress();
    $("Name").focus();
  }
  function draw(state) {
    discard();
    data = state;
    const {people, enabled, available, broken, cloud_name, max_people} = state;
    const usable = enabled && available && !broken;
    $("Settings").hidden = false;
    $("On").checked = enabled;
    $("On").disabled = broken || (!available && !enabled);
    $("Cloud").checked = cloud_name;
    $("Cloud").disabled = !usable;
    $("Add").disabled = !usable || people.length >= max_people;
    $("Try").disabled = !usable || !people.length;
    $("Wipe").disabled = !broken && !people.length;
    $("Retry").hidden = available && !broken;
    status(broken ? "O cadastro de vozes não abre com esta STORAGE_KEY. Restaure a chave ou apague todas as vozes."
      : !available ? "Falta o modelo de voz. Reconstrua o Studio ou rode python speakers.py."
      : people.length >= max_people ? "Limite de pessoas atingido." : "");
    $("List").replaceChildren();
    if (!people.length && !broken) $("List").append(node("p", "Nenhuma pessoa cadastrada.", "empty"));
    for (const p of people) {
      const row = node("article"), name = node("bdi", p.name), actions = node("div", "", "buttons");
      name.setAttribute("translate", "no");
      const path = "/speakers/people/" + encodeURIComponent(p.id);
      row.append(name, node("span", " · " + p.samples + " · "), node("span", "Autorização"),
        node("span", " " + new Date(p.consent_at * 1000).toLocaleString(LANG)));
      if (p.outdated) row.append(node("p", "Cadastro desatualizado. Refaça as gravações."));
      if (usable) actions.append(
        button("Renomear", async () => {
          const value = await promptBox("Nome da pessoa", p.name, {title: "Renomear"});
          if (value && value !== p.name) return change(path, {name: value});
        }),
        button("Refazer gravações", () => begin(p), "Substituir as gravações ao salvar?"));
      actions.append(button("Apagar pessoa", () => change(path, undefined, "DELETE"), "Apagar este cadastro definitivamente?"));
      const [shown, more] = splitActions([...actions.children], p.name);
      actions.replaceChildren(...shown, ...(more ? [more] : []));
      row.append(actions);
      $("List").append(row);
    }
  }
  async function run(fn) {
    if (pending) return;
    const current = version;
    pending = true;
    $("Settings").inert = true;
    $("Retry").hidden = true;
    if (!form.hidden) progress();
    status("Aguarde…");
    try {
      await fn(() => current === version);
    } catch (error) {
      if (current !== version) return;
      if (error.status === 403) {
        leave();
        token = "";
        location.reload();
        return;
      }
      if (data) {
        $("On").checked = data.enabled;
        $("Cloud").checked = data.cloud_name;
      }
      if (["disabled","store_broken","full","models_missing","not_found"].includes(error.code)) leave();
      if (!data) $("Retry").hidden = false;
      if (["samples_differ","already_enrolled"].includes(error.code)) samples = [];
      status(error instanceof TypeError ? "Serviço indisponível" : error.message);
    } finally {
      if (current === version) {
        pending = false;
        $("Settings").inert = false;
        if (!form.hidden) progress();
      }
    }
  }
  function change(path, body, method) {
    return run(async active => {
      const result = await api(path, body, method);
      if (!active()) return;
      if (body || method) welcome();
      draw(result);
    });
  }
  // O áudio desta tela vai só ao Studio, neste computador.
  async function listen(active, message) {
    if (talking) throw Error("A conversa por voz já está ouvindo.");
    listening = true;
    try {
      await openMic();
      if (!active()) return "";
      status(message);
      const audio = await record(active, 8000, 9000);
      if (active() && !audio) throw Error("Não ouvi nenhuma fala. Confira o microfone.");
      return audio;
    } finally {
      closeMic();
      listening = false;
    }
  }
  let entered, comeBack = false;
  const enter = () => {
    api("/speakers/guard").then(g => ($("Guard").checked = g.enabled)).catch(() => {});
    return entered = change("/speakers");
  };
  const saved = () => {
    if (comeBack && data && form.hidden) go("desk");
  };
  $("Retry").onclick = enter;
  $("On").onchange = $("Cloud").onchange = () => {
    const enabled = $("On").checked;
    return change("/speakers/settings", {enabled, cloud_name: enabled && $("Cloud").checked});
  };
  $("Guard").onchange = async () => {
    try {
      $("Guard").checked = (await api("/speakers/guard", {enabled: $("Guard").checked})).enabled;
    } catch (error) {
      $("Guard").checked = !$("Guard").checked;
      status(error.message);
    }
  };
  $("Wipe").onclick = async () => {
    if (await confirmBox("Apagar todas as vozes e desligar o reconhecimento?", {title: "Apagar todas as vozes", yes: "Apagar", danger: true})) change("/speakers", undefined, "DELETE");
  };
  $("Add").onclick = () => begin();
  $("Cancel").onclick = () => {
    comeBack = false;
    draw(data);
    $("Title").focus();
  };
  $("Name").oninput = progress;
  consent.onchange = () => consent.checked ? progress() : begin({id: editingId, name: $("Name").value});
  $("Record").onclick = () => run(async active => {
    const audio = await listen(active, "Ouvindo… leia a frase.");
    if (!audio || !active()) return;
    const result = await api("/speakers/check", {audio});
    if (!active()) return;
    if (result.ok) samples.push(audio);
    status(result.message);
  });
  $("Try").onclick = () => run(async active => {
    const audio = await listen(active, "Ouvindo… diga uma frase.");
    if (!audio || !active()) return;
    const {heard, person} = await api("/speakers/identify", {audio});
    if (!active()) return;
    status(person ? t("Parece ser") + " " + person.name
      : heard === "short" ? "Ouvi pouca fala para reconhecer. Diga uma frase maior." : "Não reconheço esta voz.");
  });
  form.onsubmit = event => {
    event.preventDefault();
    if (!consent.checked || samples.length < data.min_samples) return;
    change("/speakers/people", {name: $("Name").value.trim(), audios: samples, consent: consent.checked, person_id: editingId}).then(saved);
  };
  window.addEventListener("pagehide", leave);
  return {
    enter, leave,
    // Botão da Central: liga o recurso, abre o cadastro e, ao salvar, volta para lá.
    async add() {
      go("assistant");
      await entered;
      if (!data?.available || data.broken) return;
      if (!data.enabled) await change("/speakers/settings", {enabled: true, cloud_name: false});
      if (!data?.enabled || $("Add").disabled) return;
      begin();
      comeBack = true;
      form.scrollIntoView({block: "center"});
    },
  };
})();
