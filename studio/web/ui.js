"use strict";
const el = (id) => document.getElementById(id),
  fields = el("options").elements;
let token = "",
  stream = null,
  live = null, // câmera de rede ativa: { id, image }
  picture = "",
  usb = false,
  camera = "", // câmera de rede da aba escolhida
  config = {},
  timer,
  session = crypto.randomUUID(),
  registry = { cameras: [], terminals: [], entities: [], pending: [] },
  editing = "",
  busy = false;
/** Aviso passageiro. Um Error sai como erro e fica mais tempo; parar o ponteiro em cima segura o aviso. */
function notice(msg) {
  const box = el("toast"), bad = msg instanceof Error;
  const hide = () => {
    if (box.matches(":popover-open")) box.hidePopover();
    box.hidden = true;
  };
  const wait = () => {
    clearTimeout(timer);
    timer = setTimeout(hide, bad ? 10000 : 6000);
  };
  // Com uma janela aberta, o aviso entra nela: fora dela, ficaria atrás do fundo e sem clique.
  const home = document.querySelector("dialog[open]") || document.body;
  hide();
  if (box.parentElement !== home) home.append(box);
  box.classList.toggle("bad", bad);
  el("toastText").textContent = bad ? msg.message : msg;
  box.hidden = false;
  box.showPopover?.();
  box.onpointerenter = () => clearTimeout(timer);
  box.onpointerleave = wait;
  el("toastClose").onclick = hide;
  wait();
}
/** Enquanto a ação roda, o botão não repete o clique e mostra que está trabalhando. */
function working(b, on) {
  b.disabled = on;
  on ? b.setAttribute("aria-busy", "true") : b.removeAttribute("aria-busy");
}
async function api(path, data, method) {
  const opt = {
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
  };
  if (data !== undefined) {
    opt.method = "POST";
    opt.body = JSON.stringify(data);
  }
  if (method) opt.method = method;
  const res = await fetch(path, opt);
  const j = await res.json();
  if (!res.ok) throw Object.assign(Error(t(typeof j.detail === "string" ? j.detail : "Serviço indisponível")), {status: res.status, code: j.code});
  return j;
}
function task(id, fn, event = "onclick") {
  el(id)[event] = async (e) => {
    e.preventDefault();
    const go = el(id).tagName === "FORM" ? e.submitter || [...el(id).elements].find((b) => b.type === "submit") : el(id);
    if (go) working(go, true);
    try {
      await fn();
    } catch (err) {
      notice(err);
    } finally {
      if (go) working(go, false);
    }
  };
}
function bubble(label, msg, mine = false) {
  const d = document.createElement("div"),
    b = document.createElement("b");
  b.textContent = label;
  d.className = mine ? "bubble mine" : "bubble";
  d.append(b, document.createTextNode(msg));
  el("feed").append(d);
  el("feed").scrollTop = el("feed").scrollHeight;
  return d;
}
function welcome() {
  el("feed").replaceChildren();
  bubble(
    "Domus",
    t("Faça uma pergunta ou capture um quadro para analisar a cena. Você escolhe quando enviar a imagem."),
  );
}
function refresh() {
  el("ready").textContent = usb
    ? "Ative sua webcam"
    : registry.cameras.length
      ? "Ative a câmera"
      : "Cadastre uma câmera";
  el("hint").textContent = usb
    ? "Selecione a webcam quando o navegador pedir acesso."
    : registry.cameras.length
      ? "A imagem ao vivo aparece aqui, e o Domus passa a ver por ela."
      : "Informe o IP e as credenciais em Visão.";
  el("capture").textContent = usb
    ? stream
      ? "Capturar quadro"
      : "Ativar webcam"
    : live
      ? "Capturar quadro"
      : "Ativar câmera";
  el("voice").textContent = config.allow_voice
    ? "Ponte de voz ativa"
    : "Ponte de voz desativada";
  el("visionLabel").textContent =
    config.vision === "ollama"
      ? config.local_vision || config.local
      : config.cloud;
  el("privacy").textContent =
    config.vision === "gemini" && config.allow_cloud && !config.strict_local
      ? "Gemini habilitado"
      : "Bloqueadas no Studio";
  el("mode").options[0].textContent = "Pergunta geral · " + config.text;
}
let mode = { local: false, voice: false };
// Voz e escuta pelo Studio: a do Gemini ou a deste computador. Senão, resta a do navegador.
const ownVoice = () => config.speech === "gemini" || mode.voice;
function apply(j) {
  config = j.config;
  mode = j.mode || mode;
  el("modeTag").hidden = !mode.local;
  el("modeLocal").classList.toggle("on", mode.local);
  el("modeCloud").classList.toggle("on", !mode.local);
  for (const [k, v] of Object.entries(config)) {
    let f = fields.namedItem(k);
    if (!f) continue;
    if (f.type === "checkbox") f.checked = v;
    else f.value = v;
  }
  for (const [k, v] of Object.entries(j.saved)) {
    const f = fields.namedItem(k);
    f.value = "";
    f.placeholder = t(v ? "Salvo · vazio mantém" : "Não configurado");
    forget(f, k, v);
  }
  delete document.body.dataset.dirty;
  saved = j.saved;
  refresh();
}
let saved = {};
/** Senha ou chave salva ganha um botão para apagar, ao lado do campo. */
function forget(field, key, on) {
  let b = field.parentElement.querySelector(".forget");
  if (!b) {
    const line = node("span", "", "secret");
    b = button("", async () => {
      apply(await api("/settings", { ...config, [key]: "__DELETE__" }));
      notice("Valor apagado.");
    }, "Apagar o valor salvo neste campo?", "Apagar valor salvo");
    b.className = "forget danger";
    b.dataset.icon = "trash";
    b.setAttribute("aria-label", "Apagar valor salvo");
    b.title = t("Apagar valor salvo");
    field.before(line);
    line.append(field, b);
  }
  b.hidden = !on;
}
// Mudou algo nas configurações e ainda não salvou: a barra de salvar fica à vista.
for (const type of ["input", "change"])
  document.addEventListener(type, (e) => {
    if (e.target.form?.id === "options") document.body.dataset.dirty = "yes";
  });
task(
  "auth",
  async () => {
    // Aceita a linha inteira copiada do arquivo.
    token = el("token").value.trim().replace(/^ADMIN_TOKEN\s*=\s*/, "").replace(/^["']|["']$/g, "");
    el("loginError").hidden = true;
    try {
      apply(await api("/settings"));
    } catch (err) {
      token = "";
      sessionStorage.removeItem("domus_token");
      el("loginError").textContent = err.status === 403 ? "Token incorreto. Copie só o que vem depois de ADMIN_TOKEN=, sem espaços."
        : err instanceof TypeError ? "O painel não respondeu. Confira se o Domus está ligado." : err.message;
      el("loginError").hidden = false;
      el("token").focus();
      return;
    }
    // Só nesta aba: recarregar não pede o token de novo; fechar a aba ou sair o apaga.
    sessionStorage.setItem("domus_token", token);
    el("token").value = "";
    el("token").type = "password";
    el("tokenShow").checked = false;
    el("login").hidden = true;
    el("desk").hidden = el("tools").hidden = false;
    welcome();
    render(await api("/registry"));
    firstUse();
    start();
    meetPanel.open().catch((err) => notice(err));
  },
  "onsubmit",
);
// O modelo padrão pode não estar instalado: oferece um que esteja, em vez de falhar na primeira pergunta.
async function firstUse() {
  const box = el("firstUse"),
    // Com o Gemini no texto, a visão local é opcional: não cobra um modelo do Ollama.
    wanted = config.text === "ollama" ? [config.local, config.vision === "ollama" && (config.local_vision || config.local)].filter(Boolean) : [];
  box.hidden = true;
  if (!wanted.length) return;
  let found;
  try {
    found = await api("/catalog");
  } catch {
    el("firstText").textContent = "Falta escolher a IA. Para rodar neste computador, instale e abra o Ollama e entre de novo.";
    el("firstModel").hidden = el("firstSave").hidden = true;
    box.hidden = false;
    return;
  }
  if (registry.setup?.ai !== false && wanted.every((w) => found.some((m) => m.name === w))) return;
  // Ollama antigo não informa a capacidade (null): nesse caso, mostra todos. Menores primeiro.
  const local = found.filter((m) => !m.remote).sort((a, b) => a.gb - b.gb),
    sure = local.filter((m) => m.vision === true),
    able = (sure.length ? sure : local.filter((m) => m.vision === null)).map((m) => m.name);
  el("firstModel").replaceChildren(...able.map((n) => new Option(n, n)));
  if (able.includes("qwen3.5:4b")) el("firstModel").value = "qwen3.5:4b";
  el("firstModel").hidden = el("firstSave").hidden = !able.length;
  el("firstText").textContent = able.length
    ? "Falta escolher o modelo de IA. Estes estão instalados e entendem texto e imagem:"
    : "Nenhum modelo instalado entende imagens. No terminal, execute “ollama pull qwen3.5:4b” e entre de novo.";
  box.hidden = false;
}
task("firstSave", async () => {
  apply(await api("/settings", { ...config, local: el("firstModel").value, local_vision: "" }));
  render(await api("/registry"));
  await firstUse();
  notice("Modelo escolhido. Faça uma pergunta.");
});
task("geminiForm", async () => {
  const photos = el("geminiPhotos").checked;
  apply(await api("/setup/gemini", { key: el("geminiKey").value.trim(), photos }));
  el("geminiKey").value = "";
  render(await api("/registry"));
  if (!photos) el("talkSee").checked = false;
  await firstUse();
  await start(true);
  notice("Tudo certo. Clique em Conversar por voz ou faça uma pergunta.");
}, "onsubmit");
// Primeiro uso: IA e câmera, nessa ordem. Até lá, as outras telas não abrem.
function gate() {
  const s = registry.setup || {}, left = s.ai === false ? "ai" : s.camera === false || el("firstCamera").dataset.busy ? "camera" : "";
  document.body.dataset.setup = left;
  el("firstCamera").hidden = left !== "camera";
}
/** Formulário de câmera: escolher a marca preenche caminho e usuário e mostra a dica dela. */
function brandForm(form, extra = []) {
  const f = form.elements, pick = f.brand, brands = { ...registry.brands, ...Object.fromEntries(extra) };
  if (!pick.options.length) {
    pick.replaceChildren(...Object.entries(brands).map(([id, b]) => new Option(t(b.name), id)));
    pick.onchange = () => {
      const b = { ...registry.brands, ...Object.fromEntries(extra) }[pick.value];
      f.path.value = b.path;
      f.username.value = b.user;
      f.path.placeholder = pick.value === "hikvision" ? "/Streaming/Channels/102" : "";
      form.querySelector("[data-help]").textContent = b.help;
    };
    form.onreset = () => setTimeout(pick.onchange);
    pick.onchange();
  }
}
const cameraOf = (form) => {
  const { brand, ...v } = values(form);
  return { ...v, kind: brand === "synthetic" ? "synthetic" : "rtsp" };
};
let firstId = "";
task("firstCameraForm", async () => {
  const box = el("firstCamera"), say = el("firstCameraStatus"), v = cameraOf(el("firstCameraForm"));
  box.dataset.busy = "1"; // fica aqui até a pessoa ver o resultado, mesmo já salva
  firstId ||= slug(v.name, registry.cameras);
  el("firstCameraImage").hidden = true;
  say.textContent = "Testando a câmera. Pode levar alguns segundos…";
  try {
    render(await api("/cameras", { ...v, id: firstId }));
  } catch (err) {
    say.textContent = err.message;
    return;
  }
  el("firstCameraGo").hidden = false;
  try {
    const shot = await api("/frame?camera_id=" + encodeURIComponent(firstId));
    el("firstCameraImage").src = "data:image/jpeg;base64," + shot.image;
    el("firstCameraImage").hidden = false;
    say.textContent = "Funcionou. Esta é a imagem de agora.";
    el("firstCameraGo").textContent = "Continuar";
  } catch (err) {
    say.textContent = err.message;
    el("firstCameraGo").textContent = "Continuar assim mesmo";
  }
}, "onsubmit");
async function leaveFirstCamera() {
  delete el("firstCamera").dataset.busy;
  el("firstCameraImage").removeAttribute("src");
  el("firstCameraForm").reset(); // a senha não fica na página
  render(await api("/registry"));
  await start(true);
}
task("firstCameraGo", leaveFirstCamera);
task("firstCameraSkip", async () => {
  await api("/setup/webcam", {});
  await leaveFirstCamera();
});
async function drawMode() {
  const m = await api("/mode"), line = (name, ok) => {
    const p = node("p", "", ok ? "good" : "");
    p.append(node("span", ok ? "✓ " : "○ "), node("span", name), node("span", " · "), node("span", ok ? "pronto" : "falta"));
    return p;
  };
  const parts = [line("Conversar e entender pedidos", m.model), line("Ver pela câmera", m.model && m.sees), line("Ouvir você", m.hears), line("Falar com voz natural", m.speaks)];
  if (!m.hears || !m.speaks) parts.push(node("p", "Para ouvir e falar sem internet, feche o Domus e rode uma vez, na pasta do projeto:"), node("code", m.install));
  parts.push(node("p", "Rostos, vozes e aparelhos já funcionam neste computador. Pesquisa na internet fica desligada. A Sonoff e outras marcas podem precisar da internet para funcionar.", "meta"));
  el("modeReady").replaceChildren(...parts);
}
for (const [id, local] of [["modeCloud", false], ["modeLocal", true]])
  task(id, async () => {
    if (local === mode.local) return;
    talkEnd();
    try {
      apply(await api("/mode", { local }));
      el("modeStatus").textContent = local ? "Modo local ligado. Nada sai deste computador. A primeira resposta pode demorar mais." : "Suas escolhas voltaram.";
    } catch (err) {
      el("modeStatus").textContent = err.message;
    }
    firstUse();
    await drawMode();
  });
document.querySelector("[data-go=assistant]").addEventListener("click", () => {
  el("modeStatus").textContent = "";
  drawMode().catch((err) => notice(err));
});
task("webAccess", async () => {
  const wanted = el("webAccess").checked;
  try {
    const w = await api("/web", { enabled: wanted });
    notice(!w.enabled ? "Consulta à internet desligada." : w.ready ? "Consulta à internet ligada." : "Marcado, mas falta escolher o Gemini em Texto, com a chave salva e sem o modo local estrito.");
  } catch (err) {
    el("webAccess").checked = !wanted;
    throw err;
  }
}, "onchange");
document.querySelector("[data-go=assistant]").addEventListener("click", async () => {
  try {
    el("webAccess").checked = (await api("/web")).enabled;
  } catch (err) {
    notice(err);
  }
});
const go = (view) => document.querySelector(`[data-go=${view}]`).click();
// O que falta para usar, em ordem. Só o primeiro item é obrigatório.
async function start(show) {
  if (show) localStorage.removeItem("domus_start");
  el("desk").classList.toggle("ready", el("firstUse").hidden);
  if (localStorage.getItem("domus_start") === "off") return;
  const steps = [
    ["Escolher a IA", el("firstUse").hidden, "Gemini, com uma chave gratuita ou paga, ou Ollama, neste computador.", "Escolher", () => (el("firstUse").hidden ? go("assistant") : el("geminiKey").focus())],
    ["Conversar por voz", localStorage.getItem("domus_talked") === "yes", "Libere o microfone e a câmera quando o navegador pedir. Precisa do Gemini.", "Conversar agora", () => el("talkGo").click()],
    ["Luzes e tomadas (opcional)", registry.entities.some((e) => e.actions), "Ligue Sonoff e outros aparelhos pelo Home Assistant.", "Configurar aparelhos", () => go("automation")],
    ["Alexa (opcional)", registry.terminals.some((x) => x.kind === "alexa"), "Fale com o Domus por um Echo. Precisa de um site ou servidor seu.", "Ver como fazer", () => go("help")],
  ];
  el("startSteps").replaceChildren(
    ...steps.map(([name, ok, text, label, fn], i) => card(i + 1 + ". " + t(name), ok ? "pronto" : "falta fazer", ok, [text], ok ? [] : [button(label, fn)])),
  );
  el("start").hidden = false;
}
el("startHide").onclick = () => {
  localStorage.setItem("domus_start", "off");
  el("start").hidden = true;
};
el("startShow").onclick = async () => {
  go("desk");
  await start(true);
  scrollTo(0, 0);
};
el("lang").value = LANG;
el("lang").onchange = async () => {
  setLanguage(el("lang").value);
  if (!token) return;
  try {
    // O idioma escolhido vale também para as respostas e a voz.
    apply(await api("/settings", { ...config, language: LANG }));
    welcome();
    render(registry);
    if (!el("start").hidden) start();
    if (!el("firstUse").hidden) firstUse();
  } catch (err) {
    notice(err);
  }
};
el("exit").onclick = () => {
  sessionStorage.removeItem("domus_token");
  location.reload();
};
el("tokenShow").onchange = () => (el("token").type = el("tokenShow").checked ? "text" : "password");
task(
  "options",
  async () => {
    const data = {};
    for (let f of fields) {
      if (f.name)
        data[f.name] =
          f.type === "checkbox"
            ? f.checked
            : ["channel", "port", "stream", "memory_turns", "frame_ttl"].includes(f.name)
              ? Number(f.value)
              : f.value;
    }
    apply(await api("/settings", data));
    reset();
    render(await api("/registry"));
    firstUse();
    if (el("primaryBox").open) el("primaryBox").close();
    notice("Configuração salva.");
  },
  "onsubmit",
);
for (const [id, name, list] of [
  ["checkLocal", "ollama", "locals"],
  ["checkCloud", "gemini", "clouds"],
]) {
  task(id, async () => {
    const local = name === "ollama",
      found = local
        ? await api("/catalog")
        : (await api("/models/" + name)).map((x) => ({ name: x }));
    el(list).replaceChildren(...found.map((m) => new Option(m.name, m.name)));
    if (local)
      el("visions").replaceChildren(
        ...found.filter((m) => m.vision !== false).map((m) => new Option(m.name, m.name)),
      );
    el("list").textContent =
      found
        .map(
          (m) =>
            m.name +
            (m.vision === true ? " (texto e visão)" : m.vision === false ? " (só texto)" : "") +
            (m.remote ? " (nuvem)" : ""),
        )
        .join(" · ") || "Sem modelos disponíveis.";
    notice("Escolha o modelo no campo e salve.");
  });
}
task("state", async () =>
  bubble("Home Assistant", (await api("/status/ha")).answer),
);
function closeStream() {
  stream?.getTracks().forEach((t) => t.stop());
  stream = live = null;
  el("video").srcObject = null;
  el("video").hidden = true;
}
function reset() {
  closeStream();
  picture = "";
  el("still").hidden = true;
  el("still").removeAttribute("src");
  el("idle").hidden = false;
  el("devices").hidden = true;
  el("when").textContent = "Sem captura";
  el("mode").value = "text";
  refresh();
}
window.addEventListener("pagehide", () => (talkEnd(), closeStream()));
el("usb").onclick = () => {
  talkEnd();
  choose(true);
  localStorage.setItem("domus_camera", "usb");
  reset();
};
function choose(webcam, id = camera) {
  usb = webcam;
  camera = id;
  for (const b of el("sources").children) {
    const on = usb ? b.id === "usb" : b.dataset.camera === camera;
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", String(on));
  }
}
// Uma aba para cada câmera cadastrada. Clicar já mostra a imagem ao vivo, e uma conversa em andamento passa a ver por ela.
function cameraTabs() {
  const cams = registry.cameras, saved = localStorage.getItem("domus_camera");
  for (const b of el("sources").querySelectorAll("[data-camera]")) b.remove();
  el("usb").before(...(cams.length ? cams : [{ id: "", name: "" }]).map((c) => {
    const b = node("button", c.name || "Câmera IP");
    b.type = "button";
    b.dataset.camera = c.id;
    if (c.name) b.setAttribute("translate", "no");
    b.onclick = async () => {
      choose(false, c.id);
      reset();
      if (!c.id) return;
      localStorage.setItem("domus_camera", c.id);
      if (talking && !el("talkSee").checked) return;
      await ipCamera().catch(() => {}); // o motivo fica escrito no lugar da imagem
    };
    return b;
  }));
  const kept = [camera, saved].find((id) => id && cams.some((c) => c.id === id)) || cams[0]?.id || "";
  if (camera && camera !== kept && live) reset(); // a câmera aberta foi excluída
  choose(usb, kept);
  if (!live && !stream && !picture) refresh();
}
el("stop").onclick = () => {
  talkEnd();
  reset();
};
// Câmera de rede ao vivo: o navegador não abre RTSP, então pede ao Studio um quadro atrás do outro.
async function ipCamera() {
  const id = camera;
  if (!id) throw Error("Cadastre uma câmera em Visão.");
  meetPanel.stop();
  reset();
  const mine = (live = { id, image: "" });
  el("ready").textContent = "Conectando à câmera…";
  let last = 0, wrong = 0;
  const next = async () => {
    const shot = await api("/live?camera_id=" + encodeURIComponent(id) + "&after=" + last);
    if (live !== mine) return;
    last = shot.number;
    mine.image = shot.image;
    el("still").src = "data:image/jpeg;base64," + shot.image;
    if (el("still").hidden || wrong) {
      el("still").hidden = false;
      el("idle").hidden = true;
      el("when").textContent = t("Ao vivo") + " · " + shot.source + (shot.simulated ? t(" (simulada)") : "");
      refresh();
    }
    wrong = 0;
  };
  try {
    await next();
  } catch (err) {
    if (live === mine) {
      reset();
      el("ready").textContent = "Sem imagem";
      el("hint").textContent = err.message;
    }
    throw err;
  }
  (async () => {
    while (live === mine)
      try {
        await next();
        await pause(document.hidden ? 500 : 60);
      } catch (err) {
        if (live !== mine) return;
        mine.image = ""; // imagem velha não responde pergunta de agora
        el("when").textContent = "Reconectando à câmera…";
        if (++wrong > 5) return reset(), notice(err);
        await pause(2000);
      }
  })();
}
async function webcam() {
  if (!navigator.mediaDevices)
    throw Error("Abra em localhost ou HTTPS para acessar a webcam.");
  const id = el("devices").value;
  meetPanel.stop();
  reset();
  const view = facePanel.revision();
  const media = await navigator.mediaDevices.getUserMedia({
    video: { width: { ideal: 1280 }, height: { ideal: 720 }, ...(id && { deviceId: { exact: id } }) },
    audio: false,
  });
  if (view !== facePanel.revision()) return media.getTracks().forEach(track => track.stop());
  stream = media;
  const v = el("video");
  v.srcObject = stream;
  v.hidden = false;
  el("idle").hidden = true;
  await v.play();
  const cams = (await navigator.mediaDevices.enumerateDevices()).filter(
    (x) => x.kind === "videoinput",
  );
  if (media !== stream) return;
  el("devices").replaceChildren(
    ...cams.map((c) => new Option(c.label, c.deviceId)),
  );
  el("devices").value = stream.getVideoTracks()[0].getSettings().deviceId;
  el("devices").hidden = false;
  el("when").textContent = "Prévia local";
  refresh();
}
task("devices", webcam, "onchange");
function grab() {
  const video = el("video"),
    canvas = document.createElement("canvas");
  if (live) return live.image;
  if (!stream || !video.videoWidth) return "";
  canvas.width = Math.min(1024, video.videoWidth);
  canvas.height = (canvas.width * video.videoHeight) / video.videoWidth;
  canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.82).split(",")[1];
}
task("capture", async () => {
  let origin = "Webcam";
  if (usb && !stream) return webcam();
  if (usb) {
    if (!el("video").videoWidth) throw Error("Aguarde a prévia.");
    picture = grab();
    pictureOf = "";
    closeStream();
    el("devices").hidden = true;
  } else {
    if (!live) {
      el("capture").disabled = true;
      localStorage.setItem("domus_camera", camera);
      try {
        return await ipCamera();
      } finally {
        el("capture").disabled = Boolean(talking);
      }
    }
    if (!live.image) throw Error("Aguarde a prévia.");
    ({ id: pictureOf, image: picture } = live);
    origin = registry.cameras.find((c) => c.id === pictureOf)?.name || t("Câmera IP");
    live = null;
  }
  el("still").src = "data:image/jpeg;base64," + picture;
  el("still").hidden = false;
  el("idle").hidden = true;
  el("when").textContent = origin + " · " + new Date().toLocaleTimeString(LANG);
  el("mode").value = "image";
  refresh();
});
let pictureOf = ""; // câmera de rede do quadro capturado; vazio é a webcam
async function ask() {
  if (busy) return;
  const mode = el("mode").value,
    q = el("question").value.trim();
  if (!q) return;
  if (mode === "image" && !picture) throw Error("Capture um quadro primeiro.");
  busy = true;
  el("send").disabled = true;
  bubble(
    mode === "image" ? t("Você") + " · " + el("when").textContent : t("Você"),
    q,
    true,
  );
  const loading = bubble("Domus", t("Consultando…"));
  try {
    const view = facePanel.revision();
    let r = await api("/ask", {
      question: q,
      patient: true,
      // Com a webcam ligada e marcada para a conversa, ele vê também quando a pergunta é escrita.
      image: mode === "image" ? picture : mode === "text" && el("talkSee").checked ? grab() : "",
      view: mode === "image" ? pictureOf : live?.id || "",
      chat: mode === "text" || mode === "image",
      now: localNow(),
      zone: localZone(),
      session,
      ...(dictated.text === q && heardAs(dictated)),
    });
    dictated = {};
    if (r.later) {
      loading.lastChild.textContent = r.answer; // “estou avaliando as câmeras…”
      if (el("talk").checked) void facePanel.speak(r);
      r = await api("/ask/" + r.later);
    }
    if (view !== facePanel.revision()) return;
    facePanel.reply(r);
    el("question").value = "";
    if (el("talk").checked) await facePanel.speak(r);
    if (view === facePanel.revision()) facePanel.open(r);
  } finally {
    loading.remove();
    busy = false;
    el("send").disabled = false;
  }
}
task("ask", ask, "onsubmit");
el("question").onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    el("ask").requestSubmit();
  }
};
for (const [id, q] of [
  ["describe", "Descreva a cena."],
  ["presence", "Há alguma pessoa visível? Onde?"],
])
  task(id, () => {
    el("mode").value = "image";
    el("question").value = t(q);
    return ask();
  });
task("clear", async () => {
  await api("/clear", {});
  session = crypto.randomUUID();
  talkEnd();
  welcome();
  reset();
});
task("mic", async () => {
  if (talking) throw Error("A conversa por voz já está ouvindo.");
  dictated = {};
  if (mode.local && !mode.voice) throw Error("Falta instalar a voz local. Veja o comando em Assistente, no quadro do modo local.");
  if (ownVoice()) {
    el("mic").textContent = "Ouvindo…";
    try {
      await openMic();
      const wav = await record(() => true, 8000);
      if (wav) {
        dictated = await api("/listen", { audio: wav });
        el("question").value = dictated.text;
      }
      if (!wav || !el("question").value) notice("Não ouvi nenhuma fala. Confira o microfone.");
    } finally {
      closeMic();
      el("mic").textContent = "Ditar";
    }
    return;
  }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) throw Error("Ditado indisponível neste navegador. Use o teclado.");
  if (!(await confirmBox("O navegador pode enviar áudio ao serviço de ditado. Continuar?", { title: "Ditar" }))) return;
  const sr = new SR();
  sr.lang = LANG;
  sr.onresult = (e) => (el("question").value = e.results[0][0].transcript);
  sr.onerror = () =>
    notice("Ditado indisponível. Verifique a permissão de microfone.");
  sr.onend = () => (el("mic").textContent = "Ditar");
  sr.start();
  el("mic").textContent = "Ouvindo…";
});

// ---- conversa por voz: ouvir, entender, responder e falar, em turnos
let dictated = {}; // última fala ditada, com quem falou
const localZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "America/Sao_Paulo";
const localNow = () => new Date().toLocaleString("pt-BR", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
const heardAs = (r) => ({ heard: r.heard || "", speaker: r.person?.id || "", trust: r.trust || "" });
let talking = 0,
  mic = null,
  audio = null, // fala
  ear = null, // ouve: separado de quem fala, para congelar a voz sem deixar de ouvir
  hush = null;
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
let ears = [], micName = ""; // outros microfones da casa, abertos só na conversa
const earsSaved = () => {
  try {
    return JSON.parse(localStorage.getItem("domus_ears")) || [];
  } catch {
    return [];
  }
};
function closeMic() {
  mic?.getTracks().forEach((t) => t.stop());
  for (const x of ears) x.stream.getTracks().forEach((t) => t.stop());
  ears = [];
  mic = null;
  el("talkLevel").hidden = true;
}
// Saída de som: a escolhida pela pessoa ou a padrão do sistema. A voz do navegador segue sempre a do sistema.
async function soundOn() {
  audio = audio || new AudioContext();
  ear = ear || new AudioContext();
  await ear.resume();
  const want = localStorage.getItem("domus_output") || "";
  if (audio.setSinkId && audio.sinkId !== want)
    try {
      await audio.setSinkId(want);
    } catch {
      localStorage.removeItem("domus_output");
      if (audio.sinkId) await audio.setSinkId("");
      notice("A saída de som escolhida não está disponível. Usei a padrão do sistema.");
    }
  await audio.resume();
}
async function listOutputs() {
  const pick = el("outputs"),
    found = (await navigator.mediaDevices.enumerateDevices()).filter(
      (d) => d.kind === "audiooutput" && d.label && !["default", "communications"].includes(d.deviceId));
  if (!found.length || !audio.setSinkId) return;
  pick.replaceChildren(new Option(t("Saída padrão do sistema"), ""), ...found.map((d) => new Option(d.label, d.deviceId)));
  pick.value = localStorage.getItem("domus_output") || "";
  if (pick.selectedIndex < 0) pick.value = "";
  pick.hidden = false;
}
task("outputs", async () => {
  if (el("outputs").value) localStorage.setItem("domus_output", el("outputs").value);
  else localStorage.removeItem("domus_output");
  if (audio) await soundOn();
}, "onchange");
task("outputTest", async () => {
  if (!navigator.mediaDevices) throw Error("Abra em localhost ou HTTPS para usar o microfone.");
  // O navegador só mostra o nome das saídas depois da permissão de microfone.
  if (!mic && !(await navigator.mediaDevices.enumerateDevices()).some((d) => d.kind === "audiooutput" && d.label))
    (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((x) => x.stop());
  await soundOn();
  await listOutputs();
  [523, 659, 784].forEach((hz, i) => {
    const tone = audio.createOscillator(), volume = audio.createGain(), at = audio.currentTime + 0.05 + i * 0.25;
    tone.frequency.value = hz;
    volume.gain.setValueAtTime(0, at);
    volume.gain.linearRampToValueAtTime(0.2, at + 0.02);
    volume.gain.linearRampToValueAtTime(0, at + 0.24);
    tone.connect(volume).connect(audio.destination);
    tone.start(at);
    tone.stop(at + 0.25);
  });
});
async function openMic(want = el("mics").value, house = false) {
  if (!navigator.mediaDevices) throw Error("Abra em localhost ou HTTPS para usar o microfone.");
  const open = (id) =>
    navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, ...(id && { deviceId: { exact: id } }) },
    });
  closeMic();
  try {
    mic = await open(want);
  } catch {
    throw Error("Sem acesso ao microfone. Libere a permissão no navegador e confira se ele está conectado.");
  }
  const found = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput"),
    cam = stream?.getVideoTracks()[0],
    // Sem escolha do usuário, prefere o microfone da própria webcam em uso.
    pair = cam && found.find((d) => d.label && d.label.includes(cam.label.replace(/ *\(.*/, "")));
  el("mics").replaceChildren(...found.map((d) => new Option(d.label || "Microfone", d.deviceId)));
  if (!want && pair && pair.deviceId !== mic.getAudioTracks()[0].getSettings().deviceId) {
    closeMic();
    mic = await open(pair.deviceId);
  }
  el("mics").value = mic.getAudioTracks()[0].getSettings().deviceId;
  el("mics").hidden = false;
  const main = el("mics").value, saved = earsSaved();
  micName = saved.find((x) => x.id === main)?.name || el("mics").selectedOptions[0]?.text || "";
  if (house)
    for (const x of saved.filter((x) => x.id !== main).slice(0, 5))
      try {
        ears.push({ name: x.name, stream: await open(x.id) });
      } catch {
        notice("Um dos microfones da casa não abriu. Confira se está conectado.");
      }
  await soundOn();
  await listOutputs();
}
async function drawEars() {
  const box = el("ears"), saved = earsSaved();
  let found = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput" && !["default", "communications"].includes(d.deviceId));
  if (!found.some((d) => d.label)) {
    (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((x) => x.stop());
    found = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput" && !["default", "communications"].includes(d.deviceId));
  }
  const rows = found.map((d) => {
    const line = node("div", "", "fields"), check = node("label", d.label || "Microfone", "check"), on = node("input"), named = node("label", "Onde ele fica, como “Sala”"), name = node("input"), old = saved.find((x) => x.id === d.deviceId);
    on.type = "checkbox";
    on.checked = !!old;
    name.maxLength = 40;
    name.value = old?.name || "";
    check.prepend(on);
    named.append(name);
    line.append(check, named);
    on.onchange = name.onchange = async () => {
      const rest = earsSaved().filter((x) => x.id !== d.deviceId), said = name.value.replace(/[^\p{L}\p{N} .,()-]/gu, "").trim();
      localStorage.setItem("domus_ears", JSON.stringify(on.checked ? [...rest, { id: d.deviceId, name: said || (d.label || "Microfone").replace(/[^\p{L}\p{N} .,-]/gu, "").trim().slice(0, 40) }] : rest));
      if (talking) await openMic(undefined, true).catch((err) => notice(err));
    };
    return line;
  });
  box.replaceChildren(node("p", "Marque os que devem ouvir você na conversa e diga onde ficam. O Domus usa o que captar melhor e entende “aqui” como esse lugar."), ...rows);
}
task("earsOpen", async () => {
  el("ears").hidden = !el("ears").hidden;
  if (!el("ears").hidden) await drawEars();
});
async function wav16(blob, from) {
  const src = await ear.decodeAudioData(await blob.arrayBuffer()),
    off = new OfflineAudioContext(1, Math.max(1, Math.ceil((src.duration - from) * 16000)), 16000),
    node = off.createBufferSource();
  node.buffer = src;
  node.connect(off.destination);
  node.start(0, from);
  const pcm = (await off.startRendering()).getChannelData(0),
    v = new DataView(new ArrayBuffer(44 + pcm.length * 2)),
    put = (at, s) => [...s].forEach((c, i) => v.setUint8(at + i, c.charCodeAt(0)));
  put(0, "RIFF");
  v.setUint32(4, 36 + pcm.length * 2, true);
  put(8, "WAVEfmt ");
  v.setUint32(16, 16, true);
  v.setUint16(20, 1, true);
  v.setUint16(22, 1, true);
  v.setUint32(24, 16000, true);
  v.setUint32(28, 32000, true);
  v.setUint16(32, 2, true);
  v.setUint16(34, 16, true);
  put(36, "data");
  v.setUint32(40, pcm.length * 2, true);
  pcm.forEach((x, i) => v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x)) * 32767, true));
  const bytes = new Uint8Array(v.buffer);
  let s = "";
  for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(s);
}
// Grava até a pessoa parar de falar. Devolve "" se ninguém falou.
let place = ""; // microfone que captou melhor a última fala
// Volume da voz do Domus nos últimos instantes, para separar o eco dela de alguém falando por cima.
let tap = null, played = [];
function spokenLevel() {
  let now = window.speechSynthesis?.speaking ? 0.1 : 0; // a voz do navegador não passa por aqui: vale um volume médio
  if (tap) {
    const data = new Float32Array(1024);
    tap.getFloatTimeDomainData(data);
    now = Math.max(now, Math.sqrt(data.reduce((a, v) => a + v * v, 0) / data.length));
  }
  played = [...played.slice(-9), now];
  return Math.max(...played);
}
const rooms = {}; // por microfone: ruído do lugar e quanto da voz do Domus volta por ele
// over: chamada quando alguém fala por cima da voz do Domus. Sem ela, ouve do jeito normal.
async function record(alive, patience, limit = 25000, over = null) {
  while (alive() && !mic) await pause(50); // trocando de microfone
  if (!alive()) return "";
  const began = performance.now();
  // Com vários microfones, todos escutam a mesma fala; fica o que ouviu melhor, comparado ao ruído de cada um.
  const all = [{ stream: mic, name: micName }, ...ears].map((x) => {
    const rec = new MediaRecorder(x.stream), node = ear.createAnalyser(), src = ear.createMediaStreamSource(x.stream), parts = [], room = (rooms[x.stream.id] ??= { floor: 0.01, echo: 0, learned: 0 });
    node.fftSize = 1024;
    src.connect(node);
    rec.ondataavailable = (e) => parts.push(e.data);
    const ended = new Promise((r) => (rec.onstop = r));
    rec.start();
    return { ...x, rec, node, src, parts, ended, room, floor: over ? room.floor : 0.01, loud: 0, sum: 0, n: 0 };
  });
  const data = new Float32Array(1024);
  let spoke = 0, last = 0;
  el("talkLevel").hidden = false;
  while (alive() && mic?.active) {
    await pause(40);
    const now = performance.now();
    let level = 0;
    const voice = over && !spoke ? spokenLevel() : 0;
    for (const x of all) {
      x.node.getFloatTimeDomainData(data);
      const rms = Math.sqrt(data.reduce((a, v) => a + v * v, 0) / data.length);
      level = Math.max(level, rms);
      if (over && !spoke) {
        const back = rms / Math.max(voice, 0.01), bar = Math.max(0.015, x.floor * 3, x.room.echo * voice * 1.8);
        if (voice > 0.01 && x.room.learned < 15) {
          x.room.learned++; // no primeiro meio segundo, só aprende quanto da própria voz volta
          x.room.echo = Math.max(x.room.echo, back);
          continue;
        }
        if (voice > 0.01) x.room.echo = back > x.room.echo ? x.room.echo + (Math.min(back, 3) - x.room.echo) * 0.05 : x.room.echo * 0.998;
        x.loud = Math.max(0, x.loud + (rms > bar ? 1 : -1));
        if (x.loud < 4) continue;
        spoke = last = now;
        over();
      }
      if (rms > Math.max(0.012, x.floor * 3)) {
        x.sum += rms / Math.max(0.003, x.floor);
        x.n++;
        if (++x.loud >= 3) spoke = spoke || now, (last = now);
      } else {
        x.loud = 0;
        x.floor = Math.min(0.03, x.floor * 0.95 + rms * 0.05);
        if (!over) x.room.floor = x.floor;
      }
    }
    el("talkLevel").value = Math.min(1, level * 8);
    if (spoke ? now - last > (over ? 800 : 1000) || now - spoke > limit : now - began > patience) break;
  }
  for (const x of all) {
    x.src.disconnect();
    if (x.rec.state !== "inactive") x.rec.stop();
  }
  await Promise.all(all.map((x) => x.ended));
  if (!spoke || !alive()) return "";
  const best = all.reduce((a, b) => (b.sum > a.sum * 1.15 ? b : a)); // a soma premia quem ouviu mais forte e por mais tempo
  place = ears.length ? best.name : "";
  return wav16(new Blob(best.parts, { type: best.rec.mimeType }), Math.max(0, (spoke - began) / 1000 - (over ? 0.7 : 0.5)));
}
// Voz feminina do idioma. As deste computador vêm antes; com localOnly, só elas. Nenhuma feminina: a primeira que servir.
const FEMALE = /maria|francisca|thalita|helo[ií]sa|raquel|zira|aria|jenny|hazel|susan|samantha|luciana|helena|laura|sabina|elvira|dalia|m[oó]nica|paulina|female|feminina/i;
function pickVoice(lang, localOnly) {
  const fits = speechSynthesis.getVoices().filter((v) => v.lang.slice(0, 2) === lang.slice(0, 2) && (v.localService || !localOnly)),
    rank = (v) => (FEMALE.test(v.name) ? 4 : 0) + (v.localService ? 2 : 0) + (v.lang.replace("_", "-") === lang ? 1 : 0);
  return fits.sort((a, b) => rank(b) - rank(a))[0];
}
function browserVoice(text, localOnly = false, language = config.language) {
  return new Promise((done) => {
    if (!window.speechSynthesis) return done();
    const s = new SpeechSynthesisUtterance(text);
    s.lang = language || "pt-BR";
    const voice = pickVoice(s.lang, localOnly);
    if (voice) s.voice = voice;
    else if (localOnly) return done();
    s.onend = s.onerror = hush = done;
    speechSynthesis.cancel();
    speechSynthesis.speak(s);
  });
}
let turn = 0;
function quiet() {
  turn++;
  window.speechSynthesis?.cancel();
  hush?.();
  hush = null;
  letGo();
}
// Congela a voz onde ela está, enquanto confere se alguém falou mesmo; letGo continua do mesmo ponto.
function hold() {
  void audio?.suspend();
  window.speechSynthesis?.pause();
}
function letGo() {
  if (audio?.state === "suspended") void audio.resume();
  window.speechSynthesis?.resume();
}
/** Fala a resposta e escuta ao mesmo tempo. Devolve o que a pessoa disse por cima, ou null se ele terminou de falar. */
async function sayAndListen(r, on, state) {
  let over = false, caught = false;
  const speaking = Promise.resolve(facePanel.speak(r)).catch((err) => notice(err)).finally(() => (over = true));
  while (!over && on()) {
    caught = false;
    const wav = await record(() => on() && (caught || !over), Infinity, 25000, () => {
      caught = true;
      hold();
      state("Ouvindo… pode falar");
    });
    if (!wav) break;
    const heard = await api("/listen", { audio: wav, over: r.answer.slice(0, 4000) }).catch(() => null);
    if (!on()) return null;
    if (heard?.stop || heard?.text) {
      quiet();
      await speaking;
      return heard;
    }
    for (const x of Object.values(rooms)) x.echo = Math.max(x.echo * 1.5, 0.05); // era eco ou barulho: fica menos sensível
    state("Falando…");
    letGo();
  }
  letGo();
  await speaking;
  return null;
}
async function say(text, language = config.language) {
  quiet();
  const mine = turn;
  if (!ownVoice()) return browserVoice(text, mode.local, language);
  const sources = new Set();
  let at = 0, reader = null;
  try {
    await soundOn();
    hush = () => (reader?.cancel().catch(() => {}), sources.forEach((x) => x.stop()));
    const res = await fetch("/speak", {
      method: "POST",
      headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
      body: JSON.stringify({ text: text.slice(0, 1500), language: language || null }),
    });
    if (!res.ok) throw Error((await res.json()).detail);
    reader = res.body.getReader();
    // Toca cada pedaço de PCM (16 bits, 24 kHz) logo após o anterior.
    let rest = new Uint8Array(0);
    while (mine === turn) {
      const { done, value } = await reader.read();
      if (done || mine !== turn) break;
      const all = new Uint8Array(rest.length + value.length);
      all.set(rest);
      all.set(value, rest.length);
      const n = all.length >> 1,
        view = new DataView(all.buffer);
      rest = all.slice(n * 2);
      if (!n) continue;
      const buf = audio.createBuffer(1, n, 24000),
        out = buf.getChannelData(0),
        src = audio.createBufferSource();
      for (let i = 0; i < n; i++) out[i] = view.getInt16(i * 2, true) / 32768;
      src.buffer = buf;
      if (!tap) {
        tap = audio.createAnalyser();
        tap.fftSize = 1024;
        tap.connect(audio.destination);
      }
      src.connect(tap);
      src.onended = () => sources.delete(src);
      sources.add(src);
      at = Math.max(at, audio.currentTime + 0.12);
      src.start(at);
      at += buf.duration;
    }
  } catch (err) {
    if (mine !== turn) return;
    if (!at) {
      notice((err.message || (mode.local ? "A voz local falhou." : "A voz do Gemini falhou.")) + " Usei a voz do navegador.");
      return browserVoice(text, mode.local, language);
    }
  }
  while (mine === turn && audio.currentTime < at) await pause(50);
}
const away = () => document.querySelector("[data-view=desk]").hidden;
function talkBar() {
  el("talkBar").hidden = !talking || !away();
  el("talkBarState").textContent = el("talkState").textContent;
  el("talkBarHush").hidden = el("talkHush").hidden;
}
function talkEnd() {
  const was = talking;
  if (talking) el("talkState").textContent = "Conversa encerrada.";
  talking = 0;
  quiet();
  closeMic();
  el("talkGo").textContent = "Conversar por voz";
  el("talkHush").hidden = true;
  el("capture").disabled = false;
  el("talkBox").dataset.on = "";
  talkBar();
  if (was && away()) reset(); // terminou em outra tela: a webcam não fica ligada sem ninguém ver
}
const GOODBYE =
  /^(?:(?:encerrar|encerre|parar|terminar|finalizar|termina)(?: (?:a|la))?(?: (?:conversa|conversación|conversacion))?|(?:end|stop|finish)(?: the)?(?: (?:conversation|chat))?|tchau|até logo|goodbye|bye|bye bye|adiós|adios|hasta luego|chau|chao)(?: domus)?$/i;
async function talkLoop(id) {
  const on = () => talking === id,
    state = (s) => on() && ((el("talkState").textContent = s), (el("talkBox").dataset.on = s), (el("talkHush").hidden = s !== "Falando…"), talkBar());
  state("Falando…");
  const greeted = new Set(await meetPanel.opening(on));
  let errors = 0, language = config.language; // o da conversa, que segue o de quem fala
  let next = null; // o que a pessoa disse por cima da última resposta
  while (on()) {
    let heard = next, wav = "";
    next = null;
    if (!heard) {
      state("Ouvindo… pode falar");
      wav = await record(on, 15000);
      if (!wav) continue;
    }
    try {
      state("Entendendo…");
      heard = heard || (await api("/listen", { audio: wav }));
      const q = heard.text;
      if (!on() || !q) continue;
      language = heard.language || language;
      bubble(t("Você") + (place ? " · " + place : ""), q, true);
      localStorage.setItem("domus_talked", "yes");
      if (heard.stop) continue; // só pediu para parar de falar
      if (GOODBYE.test(q.replace(/[,!.]/g, "").trim())) {
        state("Falando…");
        await say(t("Até logo!", language), language);
        break;
      }
      state("Pensando…");
      const asking = api("/ask", { question: q, patient: true, image: el("talkSee").checked ? grab() : "", view: live?.id || "", talk: true, chat: true, now: localNow(), zone: localZone(), place, session, ...heardAs(heard) });
      asking.catch(() => {}); // o erro aparece no await abaixo
      if (heard.person && !greeted.has(heard.person.name)) {
        greeted.add(heard.person.name);
        await meetPanel.voice(heard.person.name, language);
      }
      let r = await asking;
      language = r.language || language;
      if (!on()) return;
      if (r.later) {
        const rest = api("/ask/" + r.later);
        rest.catch(() => {}); // o erro aparece no await abaixo
        facePanel.reply(r);
        state("Falando…");
        next = await sayAndListen(r, on, state);
        if (!on()) return;
        if (next) {
          rest.then(facePanel.reply).catch(() => {}); // a pessoa seguiu adiante: o resultado só aparece escrito
          continue;
        }
        state("Olhando as câmeras…");
        r = await rest;
        if (!on()) return;
      }
      facePanel.reply(r);
      state("Falando…");
      next = await sayAndListen(r, on, state);
      if (on()) facePanel.open(r);
      errors = 0;
    } catch (err) {
      if (!on()) return;
      bubble("Domus", err.message);
      if (++errors >= 3) throw err;
      await pause(1500);
    }
  }
  if (on()) talkEnd();
}
el("talkHush").onclick = el("talkBarHush").onclick = quiet;
el("talkBarBack").onclick = () => go("desk");
el("talkBarEnd").onclick = talkEnd;
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") quiet();
});
el("talkGo").onclick = async () => {
  if (talking) return talkEnd();
  meetPanel.stop();
  const id = (talking = Date.now());
  el("talkGo").textContent = "Encerrar conversa";
  try {
    if (!ownVoice()) throw Error("Para conversar por voz, escolha a voz do Gemini em Assistente ou ligue o modo local com a voz instalada.");
    if (el("talkSee").checked) {
      // Vale a câmera que a pessoa escolheu; sem escolha, a webcam. Câmera de rede fora do ar não impede a conversa.
      if (!live && !usb && !(camera && (localStorage.getItem("domus_camera") || "usb") !== "usb")) choose(true);
      if (usb && !stream) await webcam();
      else if (!usb && !live) await ipCamera().catch((err) => bubble("Domus", err.message));
    }
    await openMic(undefined, true);
    if (talking !== id) return closeMic();
    el("capture").disabled = true;
    await talkLoop(id);
  } catch (err) {
    if (talking === id) talkEnd();
    el("talkState").textContent = err.message;
    notice(err);
  }
};
el("mics").onchange = () => {
  if (talking)
    openMic(undefined, true).catch((err) => {
      talkEnd();
      notice(err);
    });
};

// ---- telas da 1.1
function node(tag, text = "", cls = "") {
  const n = document.createElement(tag);
  n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
const ICONS = [[/^(Excluir|Apagar)/, "trash"], [/^(Editar|Renomear)/, "edit"], [/^(Nova|Adicionar|Cadastrar)/, "plus"]];
/** `ask`: pergunta antes de agir. `title`: título da janela, quando o botão só tem ícone. */
function button(label, fn, ask = "", title = label) {
  const b = node("button", label), icon = ICONS.find(([re]) => re.test(label));
  b.type = "button";
  if (icon) b.dataset.icon = icon[1];
  const danger = /^(Excluir|Apagar|Revogar|Desconectar)/.test(title);
  if (danger) b.className = "danger";
  b.onclick = async () => {
    if (ask && !(await confirmBox(ask, { title, yes: danger ? title.split(" ")[0] : "Continuar", danger }))) return;
    working(b, true);
    try {
      await fn();
    } catch (err) {
      notice(err);
    } finally {
      working(b, false);
    }
  };
  return b;
}
function card(title, state, good, lines, buttons = []) {
  const c = node("section", "", "card"),
    head = node("div", "", "line"),
    acts = node("div", "", "buttons"), end = node("span", "", "end"), [shown, more] = splitActions(buttons, title);
  end.append(node("span", state, "tag" + (good ? " good" : "")), ...(more ? [more] : []));
  head.append(node("h3", title), end);
  acts.append(...shown);
  c.append(head, ...lines.filter(Boolean).map((x) => node("p", x)), acts);
  return c;
}
const clock = (s) => (s ? new Date(s * 1000).toLocaleString(LANG) : t("nunca"));
function slug(name, items) {
  const base =
      name.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "item";
  let id = base;
  for (let i = 2; items.some((x) => x.id === id); i++) id = base + "-" + i;
  return id;
}
function values(form) {
  const out = {};
  for (const f of form.elements)
    if (f.name) out[f.name] = f.type === "checkbox" ? f.checked : f.value.trim();
  return out;
}
const drop = (kind, id) => async () =>
  render(await api("/registry/" + kind + "/" + encodeURIComponent(id), undefined, "DELETE"));
function render(r) {
  registry = r;
  window.wallPanel?.draw();
  el("legacy").hidden = !r.legacy;
  el("pending").replaceChildren(
    ...r.pending.map((p) =>
      card("Aparelho não cadastrado", p.kind === "alexa" ? "Echo" : "Assist", false,
        [t("Tentou falar em ") + clock(p.at), t("Identificador: ") + p.origin],
        [button("Preencher cadastro", () => edit({ name: "", kind: p.kind, origin: p.origin, ask: true }))]),
    ),
  );
  const names = Object.fromEntries(r.cameras.map((c) => [c.id, c.name]));
  el("terminals").replaceChildren(
    ...r.terminals.map((x) =>
      card(x.name, x.status, x.status === "conectado",
        [
          { alexa: t("Echo original pela skill"), assist: t("Satélite do Home Assistant"), simulated: t("Simulado") }[x.kind] + (x.room ? " · " + x.room : ""),
          t("Câmeras: ") + (x.camera && x.cameras.map((c) => names[c]).join(", ") || t("nenhuma")),
          t("Último pedido respondido: ") + clock(x.last),
          t("Já respondeu: ") + (x.observed.map((o) => ({ ask: t("pergunta"), camera: t("câmera"), state: t("estado"), action: t("ação"), clarify: t("esclarecimento") })[o] || o).join(", ") || t("nada ainda")),
          x.kind !== "simulated" && t("Voz ouvida no aparelho: ") + (x.voice_tested || t("não testada")),
        ],
        [
          button("Editar", () => edit(x)),
          x.active && button("Revogar", async () => render(await api("/terminals/" + x.id + "/revoke", {})), t("Revogar ") + x.name + t(" agora?")),
          x.satellite && button("Consultar no HA", async () => notice((await api("/terminals/" + x.id + "/check")).answer)),
          x.kind !== "simulated" && x.active && button("Ouvi a resposta", async () => render(await api("/terminals/" + x.id + "/voice-tested", {})), "Você ouviu a resposta do Domus neste aparelho?"),
          button("Excluir", drop("terminals", x.id), "Excluir " + x.name + "?"),
        ].filter(Boolean)),
    ),
  );
  el("terminalCameras").replaceChildren(
    ...r.cameras.map((c) => {
      const l = node("label", "", "check"), i = document.createElement("input");
      i.type = "checkbox";
      i.value = c.id;
      l.append(i, document.createTextNode(c.name));
      return l;
    }),
  );
  if (!r.cameras.length) el("terminalCameras").textContent = "Cadastre uma câmera em Visão.";
  const last = (c) => c.last ? (c.last.ok ? t("Última captura: ") + clock(c.last.at) + ", " + c.last.ms + " ms" : t("Última captura falhou em ") + clock(c.last.at)) : t("Ainda não capturou");
  el("cameras").replaceChildren(
    ...r.cameras.map((c) =>
      card(c.name, c.kind === "synthetic" ? "simulada" : c.last ? (c.last.ok ? "respondeu" : "falhou") : "não testada", c.last?.ok && c.kind !== "synthetic",
        [c.room && t("Cômodo: ") + c.room, last(c)],
        c.id === "principal" ? [button("Editar", () => void openDialog(el("primaryBox")))]
          : [button("Editar", () => editCamera(c)), button("Excluir", drop("cameras", c.id), "Excluir " + c.name + "?")]),
    ),
  );
  if (!r.cameras.length) el("cameras").replaceChildren(node("p", "Nenhuma câmera ainda.", "empty full"));
  if (!r.terminals.length) el("terminals").replaceChildren(node("p", "Nenhum terminal ainda.", "empty full"));
  cameraTabs();
  brandForm(el("cameraForm"), [["synthetic", { name: "Sintética, para teste", path: "", user: "", help: "Uma imagem desenhada, para testar sem câmera." }]]);
  brandForm(el("firstCameraForm"));
  el("seedWarnings").hidden = !r.warnings?.length;
  el("seedWarnings").replaceChildren(...(r.warnings || []).map((w) => node("p", "studio/.env · " + w)));
  gate();
  el("entities").replaceChildren(
    ...(r.entities.length ? [] : [node("p", "Nenhum aparelho autorizado ainda. Siga os passos acima.", "empty full")]),
    ...r.entities.map((e) =>
      card(e.name, e.virtual ? "virtual" : e.actions ? "consulta e ação" : "só consulta", false,
        [e.entity_id, e.room && t("Cômodo: ") + e.room],
        [
          button("Ver estado", async () => notice((await api("/entities/" + e.entity_id + "/state")).answer)),
          ...(e.virtual ? [["Ligar", true], ["Desligar", false]].map(([n, on]) => button(n, async () => notice((await api("/entities/" + e.entity_id + "/test", { on })).answer))) : []),
          button("Excluir", drop("entities", e.entity_id), "Retirar " + e.name + "?"),
        ]),
    ),
  );
}
function edit(t) {
  const f = el("terminalForm");
  f.reset();
  editing = t.id || "";
  for (const i of f.elements)
    if (i.name && t[i.name] !== undefined) i.type === "checkbox" ? (i.checked = t[i.name]) : (i.value = t[i.name]);
  for (const i of el("terminalCameras").querySelectorAll("input")) i.checked = (t.cameras || []).includes(i.value);
  el("terminalTitle").textContent = editing ? window.t("Editar ") + t.name : "Cadastrar terminal";
  void openDialog(el("terminalBox"));
}
el("terminalNew").onclick = () => edit({ ask: true });
task("terminalForm", async () => {
  const v = values(el("terminalForm"));
  v.id = editing || slug(v.name, registry.terminals);
  v.cameras = [...el("terminalCameras").querySelectorAll("input:checked")].map((i) => i.value);
  v.origin = v.origin.toLowerCase();
  render(await api("/terminals", v));
  el("terminalBox").close();
  notice("Terminal salvo.");
}, "onsubmit");
let changing = null; // câmera em edição, ou null para uma nova
function editCamera(c) {
  const f = el("cameraForm").elements;
  changing = c;
  for (const i of f) if (i.name && i.name !== "brand") i.value = "";
  // A marca não fica salva: vem do caminho do vídeo.
  f.brand.value = !c ? "hikvision" : c.kind === "synthetic" ? "synthetic" : Object.keys(registry.brands).find((id) => registry.brands[id].path === c.path) || "outra";
  f.brand.onchange();
  if (c) for (const k of ["name", "room", "host", "username", "path"]) f[k].value = c[k];
  f.password.placeholder = c?.saved ? t("Salvo · vazio mantém") : "";
  el("cameraTitle").textContent = c ? t("Editar ") + c.name : "Adicionar câmera";
  void openDialog(el("cameraBox"));
}
el("cameraNew").onclick = () => editCamera(null);
task("cameraForm", async () => {
  const v = cameraOf(el("cameraForm")), { saved, last, ...old } = changing || { id: slug(v.name, registry.cameras) };
  render(await api("/cameras", { ...old, ...v }));
  el("cameraBox").close();
  el("cameraForm").elements.password.value = ""; // a senha não fica na página
  notice("Câmera salva.");
}, "onsubmit");
task("entityForm", async () => {
  render(await api("/entities", values(el("entityForm"))));
  el("entityForm").reset();
  el("foundDevices").replaceChildren();
  notice(config.allow_actions ? "Aparelho autorizado." : "Autorizado. Para ligar e desligar, ative também a permissão em Assistente.");
}, "onsubmit");
task("findDevices", async () => {
  const found = await api("/entities/found");
  el("foundDevices").replaceChildren(
    ...found.map((d) =>
      card(d.name, d.state, false, [d.entity_id], [
        button("Escolher", () => {
          const f = el("entityForm").elements;
          f.entity_id.value = d.entity_id;
          f.name.value = d.name;
          f.actions.checked = true;
          el("entityForm").scrollIntoView({ block: "center" });
          f.name.focus();
        }),
      ]),
    ),
  );
  if (!found.length) notice("Nenhuma luz ou tomada nova no Home Assistant.");
});
for (const [id, provider] of [["compareLocal", "ollama"], ["compareCloud", "gemini"]])
  task(id, async () => {
    if (provider === "gemini" && !(await confirmBox("A imagem desenhada será enviada ao Google e pode ter custo. Continuar?", { title: "Testar Gemini" }))) return;
    const r = await api("/compare", { providers: [provider] });
    el("compareImage").src = "data:image/jpeg;base64," + r.image;
    el("compareImage").hidden = false;
    el("compareResult").prepend(...r.results.map((x) =>
      node("p", x.ok ? x.provider + " · " + x.model + " · " + (x.inference_ms / 1000).toFixed(1) + " s: " + x.answer : x.provider + ": " + x.answer)));
  });
async function drawUsage() {
  const u = await api("/usage"), table = node("table"), n = (x) => x.toLocaleString(LANG);
  const row = (cells, tag = "td") => {
    const tr = node("tr");
    tr.append(...cells.map((c) => node(tag, c)));
    return tr;
  };
  const names = { text: "Conversa em texto", image: "Conversa com foto", request: "Entender pedidos sobre aparelhos", listen: "Ouvir a sua fala", speech: "Falar a resposta" };
  const tokens = (x) => n(x.input + x.output);
  table.append(row(["O que", "Chamadas hoje", "Tokens hoje", "Chamadas no mês", "Tokens no mês"], "th"),
    ...Object.entries(names).map(([k, name]) => row([name, n(u.today.kinds[k].calls), tokens(u.today.kinds[k]), n(u.month.kinds[k].calls), tokens(u.month.kinds[k])])),
    row(["Pesquisas no Google", n(u.today.searches), "—", n(u.month.searches), "—"]));
  el("usage").replaceChildren(table);
}
document.querySelector("[data-go=diagnostics]").addEventListener("click", () => drawUsage().catch((err) => notice(err)));
task("diagRun", async () => {
  const d = await api("/diagnostics");
  el("layers").replaceChildren(...d.layers.map((l) => card(l.name, l.ok ? "ok" : "verificar", l.ok, [l.detail, l.fix])));
  el("latency").textContent = d.latency.n
    ? d.latency.n + " pedidos concluídos. Mediana: " + d.latency.p50 + " ms." + (d.latency.p95 ? " p95: " + d.latency.p95 + " ms." : " p95 só com 20 ou mais.")
    : "Nenhum pedido desde que o Studio iniciou.";
  const table = node("table"), row = (cells, tag) => {
    const tr = node("tr");
    tr.append(...cells.map((c) => node(tag, String(c ?? "—"))));
    return tr;
  };
  table.append(row(["Hora", "Terminal", "Rota", "Situação", "Captura", "Modelo", "Total"], "th"),
    ...d.events.map((e) => row([new Date(e.at * 1000).toLocaleTimeString(LANG), e.terminal, e.route, e.state + (e.simulated ? " (simulado)" : ""), e.capture_ms, e.inference_ms, e.total_ms], "td")));
  el("events").replaceChildren(table);
});
task("diagExport", async () => {
  const blob = new Blob([JSON.stringify(await api("/diagnostics/report"), null, 2)], { type: "application/json" }),
    a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "domusmind-diagnostico.json";
  a.click();
  URL.revokeObjectURL(a.href);
});
let skill = "";
async function setup() {
  const d = await api("/alexa/setup");
  skill = d.skill;
  el("setupSteps").replaceChildren(
    ...d.steps.map((s) => node("p", (s.ok ? "✓ " : "○ ") + s.name + (s.ok ? "" : " · pendente"), s.ok ? "good" : "tag")),
  );
}
task("setupCheck", setup);
task("copySkill", async () => {
  if (!skill) await setup();
  await navigator.clipboard.writeText(skill);
  notice("Modelo copiado. Cole no JSON Editor da skill.");
});
for (const b of document.querySelectorAll("[data-go]"))
  b.onclick = async () => {
    for (const x of document.querySelectorAll("[data-go]")) {
      x.classList.toggle("on", x === b);
      x === b ? x.setAttribute("aria-current", "page") : x.removeAttribute("aria-current");
    }
    sideMenu(false);
    if (el("desk").dataset.shown !== b.dataset.go) scrollTo(0, 0);
    el("desk").dataset.shown = b.dataset.go;
    document.title = b.textContent + " · DomusMind";
    for (const m of document.querySelectorAll(".screen")) m.hidden = m.dataset.view !== b.dataset.go;
    facePanel.leave();
    voicePanel.leave();
    meetPanel.stop();
    if (b.dataset.go === "desk") meetPanel.refresh().catch((err) => notice(err));
    // A conversa por voz continua em qualquer tela, com um aviso fixo para voltar ou encerrar; sem ela, sair da Central desliga a webcam.
    if (b.dataset.go !== "desk" && !(talking && el("talkSee").checked)) reset(), refresh();
    talkBar();
    window.wallPanel?.draw();
    if (b.dataset.go === "vision") facePanel.enter();
    if (b.dataset.go === "assistant") voicePanel.enter();
    try {
      if (b.dataset.go === "terminals" || b.dataset.go === "vision") render(await api("/registry"));
      if (b.dataset.go === "help") await setup();
    } catch (err) {
      notice(err);
    }
  };
// No celular, o menu é uma gaveta.
function sideMenu(open) {
  const was = "menu" in document.body.dataset;
  if (open) document.body.dataset.menu = "";
  else delete document.body.dataset.menu;
  el("menuGo").setAttribute("aria-expanded", String(open));
  if (open) document.querySelector("nav .on")?.focus();
  else if (was && el("tools").contains(document.activeElement)) el("menuGo").focus();
}
el("menuGo").onclick = () => sideMenu(!("menu" in document.body.dataset));
el("menuShade").onclick = () => sideMenu(false);
document.addEventListener("keydown", (e) => e.key === "Escape" && sideMenu(false));
// O INICIAR abre o painel já autenticado: o token vem após o #, que não sai do navegador, e some do endereço.
{
  const m = /^#token=([\w-]{32,})$/.exec(location.hash);
  if (m) {
    history.replaceState(null, "", location.pathname);
  }
  const known = m?.[1] || sessionStorage.getItem("domus_token");
  if (known) {
    el("token").value = known;
    el("auth").requestSubmit();
  }
}
