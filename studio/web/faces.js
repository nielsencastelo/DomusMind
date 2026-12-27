"use strict";
const facePanel = (() => {
  const $ = key => el("face" + key);
  const video = $("Video"), consent = $("Consent"), form = $("Form");
  let version = 0, data, editingId, samples = [], pending = false;
  const status = message => $("Status").textContent = message;
  const stop = media => media?.getTracks().forEach(track => track.stop());

  function discard() {
    version++;
    pending = false;
    stop(video.srcObject);
    video.srcObject = null;
    video.hidden = form.hidden = true;
    samples = [];
    editingId = "";
    form.reset();
    consent.checked = false;
    $("Name").value = "";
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
    const n = samples.length;
    $("Count").textContent = n + " / " + data.max_samples;
    $("Pose").textContent = ["Olhe de frente.", "Vire um pouco à esquerda.", "Vire um pouco à direita.",
      "Já pode salvar ou levantar um pouco o queixo.", "Já pode salvar ou baixar um pouco o queixo.", "Salve o cadastro."][n];
    $("Start").hidden = !!video.srcObject;
    $("Start").disabled = pending || !consent.checked || !$("Name").value.trim();
    $("Snap").hidden = !video.srcObject;
    $("Snap").disabled = pending || !consent.checked || !video.videoWidth || n >= data.max_samples;
    $("Save").disabled = pending || !consent.checked || n < data.min_samples;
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
    const full = people.length >= max_people;
    $("Settings").hidden = false;
    $("On").checked = enabled;
    $("On").disabled = broken || (!available && !enabled);
    $("Cloud").checked = cloud_name;
    $("Cloud").disabled = broken || !enabled || !available;
    $("Add").disabled = broken || !available || !enabled || full;
    $("Wipe").disabled = !broken && !people.length;
    $("Retry").hidden = available && !broken;
    status(broken ? "Cadastro ilegível. Restaure a STORAGE_KEY ou apague todos os rostos."
      : !available ? "Modelos indisponíveis. Rode python faces.py no Studio."
      : full ? "Limite de pessoas atingido." : "");
    $("List").replaceChildren();
    if (!people.length && !broken) $("List").append(node("p", "Nenhuma pessoa cadastrada.", "empty"));
    for (const p of people) {
      const row = node("article"), name = node("bdi", p.name), actions = node("div", "", "buttons");
      name.setAttribute("translate", "no");
      const path = "/faces/people/" + encodeURIComponent(p.id);
      row.append(name, node("span", " · " + p.samples + " · "), node("span", "Autorização"),
        node("span", " " + new Date(p.consent_at * 1000).toLocaleString(LANG)));
      if (p.outdated) row.append(node("p", "Cadastro desatualizado. Refaça as fotos."));
      if (enabled && available && !broken) actions.append(
        button("Renomear", async () => {
          const value = await promptBox("Nome da pessoa", p.name, {title: "Renomear"});
          if (value && value !== p.name) return change(path, {name: value});
        }),
        button("Refazer fotos", () => begin(p), "Substituir as fotos ao salvar?"));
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
      if (data) {
        $("On").checked = data.enabled;
        $("Cloud").checked = data.cloud_name;
      }
      if (error.status === 403) {
        leave();
        token = "";
        location.reload();
        return;
      }
      if (["disabled","store_broken","full","models_missing","not_found"].includes(error.code)) {
        leave();
        $("Retry").hidden = false;
      } else if (!data) $("Retry").hidden = false;
      if (["samples_differ","already_enrolled"].includes(error.code) || error.status === 413) samples = [];
      status(error.status === 413 ? "Fotos grandes demais. Tire novamente."
        : error instanceof TypeError ? "Serviço indisponível" : error.message);
    } finally {
      if (current === version) {
        pending = false;
        if (!form.hidden) progress();
      }
      $("Settings").inert = pending;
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
  let entered, comeBack = false;
  const enter = () => entered = change("/faces");
  const saved = () => {
    if (comeBack && data && form.hidden) go("desk");
  };
  $("Retry").onclick = enter;
  $("On").onchange = $("Cloud").onchange = () => {
    const enabled = $("On").checked, cloud_name = enabled && $("Cloud").checked;
    return change("/faces/settings", {enabled, cloud_name});
  };
  $("Wipe").onclick = async () => {
    if (await confirmBox("Apagar todos os cadastros e desligar o reconhecimento?", {title: "Apagar todos os rostos", yes: "Apagar", danger: true})) change("/faces", undefined, "DELETE");
  };
  $("Add").onclick = () => begin();
  $("Cancel").onclick = () => {
    comeBack = false;
    draw(data);
    $("Title").focus();
  };
  $("Name").oninput = progress;
  consent.onchange = () => consent.checked ? progress() : begin({id: editingId, name: $("Name").value});
  video.onloadedmetadata = () => { if (!form.hidden) progress(); };
  $("Start").onclick = () => run(async active => {
    if (!consent.checked || !$("Name").value.trim()) return status("");
    let media;
    try {
      media = await navigator.mediaDevices.getUserMedia({video: true, audio: false});
    } catch {
      throw Error("Não foi possível abrir a webcam. Verifique a permissão.");
    }
    if (!active()) return stop(media);
    video.srcObject = media;
    video.hidden = false;
    status("");
  });
  $("Snap").onclick = () => run(async active => {
    if (!consent.checked || !video.videoWidth || samples.length >= data.max_samples) return;
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = video.videoWidth * scale;
    canvas.height = video.videoHeight * scale;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    const image = canvas.toDataURL("image/jpeg", 0.78).split(",")[1];
    canvas.width = 0;
    if (!image || image.length > 440000) throw Error("Fotos grandes demais. Tire novamente.");
    const result = await api("/faces/check", {image});
    if (!active()) return;
    if (result.ok) samples.push(image);
    status(result.message);
  });
  form.onsubmit = event => {
    event.preventDefault();
    if (!consent.checked || samples.length < data.min_samples) return;
    $("Cancel").disabled = consent.disabled = true;
    change("/faces/people", {name: $("Name").value.trim(), images: samples, consent: consent.checked, person_id: editingId})
      .finally(() => { $("Cancel").disabled = consent.disabled = false; }).then(saved);
  };
  window.addEventListener("pagehide", leave);
  return {
    enter, leave, revision: () => version,
    // Botão da Central: liga o recurso, abre o cadastro e, ao salvar, volta para lá.
    async add() {
      go("vision");
      await entered;
      if (!data?.available || data.broken) return;
      if (!data.enabled) await change("/faces/settings", {enabled: true, cloud_name: false});
      if (!data?.enabled || $("Add").disabled) return;
      begin();
      comeBack = true;
      form.scrollIntoView({block: "center"});
    },
    reply(r) {
      const label = r.person ? " · " + t("Parece ser") + " " + r.person.name : "";
      const said = bubble(r.provider + " · " + r.model + " · " + r.seconds + " s" + label, r.answer);
      if (r.routines) void routinePanel.show().catch(err => notice(err)); // a lista aparece junto com a resposta, sem esperar a voz
      if (r.shots?.length) {
        window.wallPanel?.looked(r.shots.map(x => x.camera));
        const line = node("div", "", "shots" + (r.shots.length === 1 ? " one" : ""));
        line.append(...r.shots.map(x => {
          const f = node("figure"), img = node("img"), name = node("figcaption", x.name);
          img.src = "data:image/jpeg;base64," + x.image;
          img.alt = x.name;
          name.setAttribute("translate", "no");
          f.append(img, name);
          return f;
        }));
        said.append(line);
        el("feed").scrollTop = el("feed").scrollHeight;
      }
      if (!r.sources) return;
      const line = node("small", t("Fontes:"), "sources");
      for (const page of r.sources) {
        const link = node("a", page.name);
        Object.assign(link, {href: page.url, target: "_blank", rel: "noreferrer noopener"});
        line.append(" ", link);
      }
      said.append(line);
    },
    speak(r) {
      if (!r.private) return say(r.answer, r.language); // private: cita um nome que não foi autorizado para o Google
      quiet();
      return browserVoice(r.answer, true, r.language);
    },
    open(r) {
      if (r.action === "watch") return routinePanel.sync(true).catch(err => notice(err));
      if (r.action === "open_routines") return go("routines");
      if (r.action === "open_voices") {
        go("assistant");
        el("voiceTitle").focus();
      }
      if (r.action !== "open_faces") return;
      go("vision");
      $("Title").focus();
    },
  };
})();
