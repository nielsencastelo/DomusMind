"use strict";
// Central: atalhos para cadastrar rosto e voz, e a saudação a quem o Domus reconhece.
const meetPanel = (() => {
  const $ = key => el("meet" + key);
  let turn = 0, faces, voices, media, listening = false;
  const usable = d => !!d?.enabled && d.available && !d.broken && d.people.length > 0;
  const status = message => $("Status").textContent = message;

  function stop() {
    turn++;
    media?.getTracks().forEach(track => track.stop());
    media = null;
    if (listening) closeMic();
    listening = false;
    $("Now").textContent = "Me reconheça agora";
    ready();
  }
  function ready() {
    $("Now").disabled = !usable(faces) && !usable(voices);
    $("Voice").disabled = !usable(voices);
  }
  function step(title, d, missing, text, label, add, view) {
    const names = (d?.people || []).map(p => p.name).join(", "), ready = usable(d);
    return card(title, ready ? "pronto" : names ? "desligado" : "falta cadastrar", ready,
      [names ? t("Cadastrados: {0}").replace("{0}", () => names) : text, d && !d.available ? missing : ""],
      [button(names ? "Cadastrar outra pessoa" : label, add), ...(names ? [button("Gerenciar", () => go(view))] : [])]);
  }
  async function refresh() {
    [faces, voices] = await Promise.all([api("/faces"), api("/speakers")]);
    $("Steps").replaceChildren(
      step("Seu rosto", faces, "Modelos indisponíveis. Rode python faces.py no Studio.",
        "Tire três fotos pela webcam. As fotos não ficam guardadas.", "Cadastrar meu rosto", () => facePanel.add(), "vision"),
      step("Sua voz", voices, "Falta o modelo de voz. Reconstrua o Studio ou rode python speakers.py.",
        "Leia três frases. As gravações não ficam guardadas.", "Cadastrar minha voz", () => voicePanel.add(), "assistant"));
    // Quem já se cadastrou vê só os botões; a conversa sobe na tela.
    if ($("Box").hidden) $("More").open = !(usable(faces) && usable(voices));
    if (!media && !listening) ready();
    $("Auto").checked = localStorage.getItem("domus_meet") === "yes";
    $("Box").hidden = false;
    el("desk").classList.toggle("known", usable(faces) || usable(voices)); // já cadastrado: a conversa vem primeiro
  }
  // Até cinco olhadas em quatro segundos. Devolve os rostos da última, ou da primeira com alguém conhecido.
  async function look(video, on) {
    let found = [];
    for (let i = 0; i < 5 && on(); i++) {
      if (video.videoWidth) {
        const canvas = document.createElement("canvas"), scale = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
        canvas.width = video.videoWidth * scale;
        canvas.height = video.videoHeight * scale;
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
        found = (await api("/faces/identify", {image: canvas.toDataURL("image/jpeg", 0.8).split(",")[1]})).faces;
        if (found.some(f => f.person)) return found;
      }
      await pause(700);
    }
    return found;
  }
  function hello(names, language = config.language) {
    const hour = new Date().getHours();
    const part = t(hour >= 5 && hour < 12 ? "Bom dia" : hour >= 12 && hour < 18 ? "Boa tarde" : "Boa noite", language);
    return names.length ? part + ", " + names.join(", ") + "!" : part + "!";
  }
  // O nome só vai à voz do Google com a autorização daquele cadastro. Senão, fala a voz deste computador.
  async function speak(text, cloud, language) {
    if (cloud || mode.voice) return say(text, language);
    quiet();
    for (let i = 0; i < 10 && window.speechSynthesis && !speechSynthesis.getVoices().length; i++) await pause(100);
    return browserVoice(text, true, language);
  }
  async function greet(names, source, how, language) {
    const text = hello(names, language);
    status(text);
    localStorage.setItem("domus_met", Date.now());
    bubble("Domus · " + t(how), text);
    // Sem nenhum clique na página, o navegador não deixa falar: a saudação fica escrita.
    if (navigator.userActivation?.hasBeenActive !== false) await speak(text, source.cloud_name, language);
  }
  async function meet(voiceOnly = false) {
    stop();
    const mine = turn, on = () => mine === turn;
    let seen = [];
    $("Now").textContent = "Parar";
    $("Voice").disabled = true;
    try {
      if (usable(faces) && !voiceOnly) {
        status("Olhe para a webcam…");
        const id = el("devices").value;
        let opened;
        try {
          opened = await navigator.mediaDevices.getUserMedia({video: id ? {deviceId: {exact: id}} : true});
        } catch {
          if (!usable(voices)) throw Error("Não foi possível abrir a webcam. Verifique a permissão.");
        }
        if (!on()) return opened?.getTracks().forEach(track => track.stop());
        if (opened) {
          media = opened;
          const video = document.createElement("video");
          video.muted = true;
          video.srcObject = media;
          await video.play();
          seen = await look(video, on);
          media?.getTracks().forEach(track => track.stop());
          media = null;
          if (!on()) return;
        }
        const names = seen.filter(f => f.person).map(f => f.person.name);
        if (names.length) return await greet(names, faces, "Reconhecido pelo rosto");
      }
      if (usable(voices)) {
        listening = true;
        await openMic();
        if (!on()) return;
        status("Diga uma frase, como: “Oi, Domus, cheguei em casa e quero conversar.”");
        const audio = await record(on, 8000, 9000);
        closeMic();
        listening = false;
        if (!on()) return;
        if (!audio && voiceOnly) return status("Não ouvi nenhuma fala. Confira o microfone.");
        if (audio) {
          status("Aguarde…");
          const {person, heard} = await api("/speakers/identify", {audio});
          if (!on()) return;
          if (person) return await greet([person.name], voices, "Reconhecido pela voz");
          return status(heard === "short" ? "Ouvi pouca fala para reconhecer. Diga uma frase maior." : "Não reconheço esta voz.");
        }
      }
      status(seen.length ? "Vejo você, mas ainda não conheço seu rosto. Cadastre-se acima." : "Não reconheci ninguém. Olhe para a câmera, com luz de frente, e tente de novo.");
    } catch (error) {
      if (on()) status(error.message);
    } finally {
      if (on()) stop();
    }
  }
  $("Now").onclick = () => {
    if ($("Now").textContent !== t("Me reconheça agora")) {
      stop();
      return status("");
    }
    if (talking) return status("A conversa por voz já está ouvindo.");
    return meet();
  };
  $("Voice").onclick = () => talking ? status("A conversa por voz já está ouvindo.") : meet(true);
  $("Auto").onchange = () => $("Auto").checked ? localStorage.setItem("domus_meet", "yes") : localStorage.removeItem("domus_meet");
  window.addEventListener("pagehide", stop);
  return {
    refresh, stop,
    async open() {
      await refresh();
      // Recarregar a página não repete a saudação: no máximo uma automática a cada meia hora. Guarda só a hora, nunca o nome.
      const last = Number(localStorage.getItem("domus_met")) || 0;
      if ($("Auto").checked && Date.now() - last > 30 * 60000 && (usable(faces) || usable(voices))) await meet();
    },
    // Começo da conversa por voz: o cumprimento usa a webcam que a pessoa já ligou.
    async opening(on) {
      const plain = t("Oi! Eu sou o Domus. Pode falar.", config.language);
      let names = [];
      if (stream && el("talkSee").checked && usable(faces))
        try {
          names = (await look(el("video"), on)).filter(f => f.person).map(f => f.person.name);
        } catch { /* sem reconhecimento, a conversa começa como sempre */ }
      if (!on()) return names;
      if (!names.length) await say(plain);
      else {
        const text = hello(names) + " " + t("Pode falar.", config.language);
        bubble("Domus · " + t("Reconhecido pelo rosto"), text);
        await speak(text, faces.cloud_name);
      }
      return names;
    },
    voice: (name, language) => greet([name], voices || {}, "Reconhecido pela voz", language),
  };
})();
