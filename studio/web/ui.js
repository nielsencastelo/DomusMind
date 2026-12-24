"use strict";
const el = (id) => document.getElementById(id),
  fields = el("options").elements;
let token = "",
  stream = null,
  picture = "",
  usb = false,
  config = {},
  timer,
  session = crypto.randomUUID(),
  busy = false;
function notice(msg) {
  if (el("prefs").open) {
    el("note").textContent = msg;
    return;
  }
  el("toast").textContent = msg;
  el("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => (el("toast").hidden = true), 6000);
}
async function api(path, data) {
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
  const res = await fetch(path, opt);
  const j = await res.json();
  if (!res.ok) throw Error(j.detail || "Serviço indisponível");
  return j;
}
function task(id, fn, event = "onclick") {
  el(id)[event] = async (e) => {
    e.preventDefault();
    el(id).disabled = true;
    try {
      await fn();
    } catch (err) {
      notice(err.message);
    } finally {
      el(id).disabled = false;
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
    "Faça uma pergunta ou capture um quadro para analisar a cena. Você escolhe quando enviar a imagem.",
  );
}
function refresh() {
  el("ready").textContent = usb
    ? "Ative sua webcam"
    : config.host
      ? "Hikvision pronta para teste"
      : "Configure a Hikvision";
  el("hint").textContent = usb
    ? "Selecione a EMEET quando o navegador pedir acesso."
    : config.host
      ? "Capture uma imagem para verificar a conexão."
      : "Informe o IP e as credenciais em Configurar.";
  el("capture").textContent = usb
    ? stream
      ? "Capturar quadro"
      : "Ativar webcam"
    : "Capturar quadro";
  el("voice").textContent = config.allow_voice
    ? "Ponte de voz ativa"
    : "Ponte de voz desativada";
  el("visionLabel").textContent =
    config.vision === "ollama" ? config.local : config.cloud;
  el("privacy").textContent =
    config.vision === "gemini" && config.allow_cloud
      ? "Gemini habilitado"
      : "Bloqueadas no Studio";
  el("mode").options[0].textContent = "Pergunta geral · " + config.text;
}
function apply(j) {
  config = j.config;
  for (const [k, v] of Object.entries(config)) {
    let f = fields.namedItem(k);
    if (f.type === "checkbox") f.checked = v;
    else f.value = v;
  }
  for (const [k, v] of Object.entries(j.saved)) {
    const f = fields.namedItem(k);
    f.value = "";
    f.placeholder = v ? "Salvo · vazio mantém" : "Não configurado";
  }
  refresh();
}
task(
  "auth",
  async () => {
    token = el("token").value.trim();
    apply(await api("/settings"));
    el("token").value = "";
    el("login").hidden = true;
    el("desk").hidden = el("tools").hidden = false;
    welcome();
  },
  "onsubmit",
);
task("open", async () => {
  apply(await api("/settings"));
  el("note").textContent = "";
  el("prefs").showModal();
});
el("close").onclick = () => el("prefs").close();
el("exit").onclick = () => location.reload();
task(
  "options",
  async () => {
    const data = {};
    for (let f of fields) {
      if (f.name)
        data[f.name] =
          f.type === "checkbox"
            ? f.checked
            : ["channel", "port", "stream"].includes(f.name)
              ? Number(f.value)
              : f.value;
    }
    apply(await api("/settings", data));
    reset();
    el("note").textContent = "Configuração salva.";
  },
  "onsubmit",
);
for (const [id, name, list] of [
  ["checkLocal", "ollama", "locals"],
  ["checkCloud", "gemini", "clouds"],
]) {
  task(id, async () => {
    const models = await api("/models/" + name);
    el(list).replaceChildren(...models.map((x) => new Option(x, x)));
    el("list").textContent = models.join(" · ") || "Sem modelos disponíveis.";
    el("note").textContent = "Escolha o ID no campo de modelo e salve.";
  });
}
task("checkCore", async () => notice((await api("/status/domus")).answer));
task("state", async () =>
  bubble("Home Assistant", (await api("/status/ha")).answer),
);
function closeStream() {
  stream?.getTracks().forEach((t) => t.stop());
  stream = null;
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
window.addEventListener("pagehide", closeStream);
for (let id of ["ip", "usb"])
  el(id).onclick = () => {
    usb = id === "usb";
    el("usb").classList.toggle("on", usb);
    el("ip").classList.toggle("on", !usb);
    reset();
  };
el("stop").onclick = reset;
async function webcam() {
  if (!navigator.mediaDevices)
    throw Error("Abra em localhost ou HTTPS para acessar a webcam.");
  const id = el("devices").value;
  reset();
  stream = await navigator.mediaDevices.getUserMedia({
    video: id ? { deviceId: { exact: id } } : true,
    audio: false,
  });
  const v = el("video");
  v.srcObject = stream;
  v.hidden = false;
  el("idle").hidden = true;
  await v.play();
  const cams = (await navigator.mediaDevices.enumerateDevices()).filter(
    (x) => x.kind === "videoinput",
  );
  el("devices").replaceChildren(
    ...cams.map((c) => new Option(c.label, c.deviceId)),
  );
  el("devices").value = stream.getVideoTracks()[0].getSettings().deviceId;
  el("devices").hidden = false;
  el("when").textContent = "Prévia local";
  refresh();
}
task("devices", webcam, "onchange");
task("capture", async () => {
  if (usb && !stream) return webcam();
  if (usb) {
    const video = el("video"),
      canvas = document.createElement("canvas");
    if (!video.videoWidth) throw Error("Aguarde a prévia.");
    canvas.width = Math.min(1024, video.videoWidth);
    canvas.height = (canvas.width * video.videoHeight) / video.videoWidth;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    picture = canvas.toDataURL("image/jpeg", 0.82).split(",")[1];
    closeStream();
    el("devices").hidden = true;
  } else {
    reset();
    el("usb").disabled = true;
    try {
      picture = (await api("/frame")).image;
    } finally {
      el("usb").disabled = false;
    }
  }
  el("still").src = "data:image/jpeg;base64," + picture;
  el("still").hidden = false;
  el("idle").hidden = true;
  el("when").textContent = "Quadro · " + new Date().toLocaleTimeString("pt-BR");
  el("mode").value = "image";
  refresh();
});
async function ask() {
  if (busy) return;
  const mode = el("mode").value,
    q = el("question").value.trim();
  if (!q) return;
  if (mode === "image" && !picture) throw Error("Capture um quadro primeiro.");
  if (
    mode === "core" &&
    !confirm(
      "O chat original pode executar ações, acessar outras câmeras e usar provedores próprios. Enviar?",
    )
  )
    return;
  busy = true;
  el("send").disabled = true;
  bubble(
    mode === "image" ? "Você · " + el("when").textContent : "Você",
    q,
    true,
  );
  const loading = bubble("Domus", "Consultando…");
  try {
    const r = await api("/ask", {
      question: q,
      image: mode === "image" ? picture : "",
      core: mode === "core",
      session,
    });
    bubble(r.provider + " · " + r.model + " · " + r.seconds + " s", r.answer);
    el("question").value = "";
    if (el("talk").checked && window.speechSynthesis) {
      const s = new SpeechSynthesisUtterance(r.answer);
      s.lang = "pt-BR";
      speechSynthesis.cancel();
      speechSynthesis.speak(s);
    }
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
    el("question").value = q;
    return ask();
  });
task("clear", async () => {
  await api("/clear", {});
  session = crypto.randomUUID();
  window.speechSynthesis?.cancel();
  welcome();
  reset();
});
task("mic", () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) throw Error("Ditado indisponível neste navegador. Use o teclado.");
  if (
    !confirm("O navegador pode enviar áudio ao serviço de ditado. Continuar?")
  )
    return;
  const sr = new SR();
  sr.lang = "pt-BR";
  sr.onresult = (e) => (el("question").value = e.results[0][0].transcript);
  sr.onerror = () =>
    notice("Ditado indisponível. Verifique a permissão de microfone.");
  sr.onend = () => (el("mic").textContent = "Ditar");
  sr.start();
  el("mic").textContent = "Ouvindo…";
});
