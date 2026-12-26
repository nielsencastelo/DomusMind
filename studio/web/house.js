"use strict";
// Automação: liga, conecta e configura o Home Assistant sem abrir o site dele.
const HOUSE_WORDS = [
  ["Luzes e tomadas", "Lights and plugs", "Luces y enchufes"],
  ["Aparelhos autorizados", "Authorized devices", "Aparatos autorizados"],
  ["Configuração manual", "Manual setup", "Configuración manual"],
  ["1. Central da casa (Home Assistant)", "1. Home hub (Home Assistant)", "1. Central de la casa (Home Assistant)"],
  ["2. Aparelhos que já conheço", "2. Devices I already know", "2. Aparatos que ya conozco"],
  ["3. Adicionar aparelhos", "3. Add devices", "3. Agregar aparatos"],
  ["O Home Assistant é o programa que fala com as marcas de luzes e tomadas. Ele roda neste computador, e eu configuro para você.", "Home Assistant is the program that talks to the light and plug brands. It runs on this computer, and I set it up for you.", "Home Assistant es el programa que habla con las marcas de luces y enchufes. Funciona en este equipo y yo lo configuro por ti."],
  ["Verificando…", "Checking…", "Comprobando…"],
  ["desligado", "off", "apagado"],
  ["conectado", "connected", "conectado"],
  ["falta criar a conta", "account needed", "falta crear la cuenta"],
  ["falta entrar", "sign-in needed", "falta entrar"],
  ["Ligar para mim", "Start it for me", "Encender por mí"],
  ["Abre o Docker Desktop, se ele estiver fechado. Na primeira vez, baixa cerca de 1 GB e pode levar alguns minutos.", "Opens Docker Desktop if it is closed. The first time it downloads about 1 GB and may take a few minutes.", "Abre Docker Desktop si está cerrado. La primera vez descarga cerca de 1 GB y puede tardar unos minutos."],
  ["Na pasta do projeto, abra o PowerShell e execute:", "In the project folder, open PowerShell and run:", "En la carpeta del proyecto, abre PowerShell y ejecuta:"],
  ["Já liguei, procurar de novo", "It is on, look again", "Ya lo encendí, buscar de nuevo"],
  ["Já tenho um Home Assistant em outro aparelho", "I already have Home Assistant on another device", "Ya tengo Home Assistant en otro aparato"],
  ["Esqueci a senha do Home Assistant", "I forgot the Home Assistant password", "Olvidé la contraseña de Home Assistant"],
  ["Não precisa cadastrar tudo de novo. Na pasta do projeto, abra o PowerShell e execute o comando abaixo. Ele mostra o seu usuário e troca só a senha; os aparelhos ficam.", "No need to set everything up again. In the project folder, open PowerShell and run the command below. It shows your username and changes only the password; the devices stay.", "No hace falta registrar todo de nuevo. En la carpeta del proyecto, abre PowerShell y ejecuta el comando de abajo. Muestra tu usuario y cambia solo la contraseña; los aparatos quedan."],
  ["Endereço na sua rede", "Address on your network", "Dirección en tu red"],
  ["Usar este endereço", "Use this address", "Usar esta dirección"],
  ["Voltar ao deste computador", "Go back to this computer's", "Volver al de este equipo"],
  ["Preparando…", "Getting ready…", "Preparando…"],
  ["Abrindo o Docker Desktop…", "Opening Docker Desktop…", "Abriendo Docker Desktop…"],
  ["Baixando e ligando o Home Assistant…", "Downloading and starting Home Assistant…", "Descargando y encendiendo Home Assistant…"],
  ["Quase pronto: o Home Assistant está iniciando…", "Almost there: Home Assistant is starting…", "Casi listo: Home Assistant se está iniciando…"],
  ["O Docker Desktop não está instalado. Instale em docker.com e tente de novo.", "Docker Desktop is not installed. Install it from docker.com and try again.", "Docker Desktop no está instalado. Instálalo desde docker.com e inténtalo de nuevo."],
  ["O Docker Desktop não ficou pronto. Abra-o, espere e tente de novo.", "Docker Desktop did not get ready. Open it, wait and try again.", "Docker Desktop no quedó listo. Ábrelo, espera e inténtalo de nuevo."],
  ["O Home Assistant não ligou. Confira o Docker Desktop e tente de novo.", "Home Assistant did not start. Check Docker Desktop and try again.", "Home Assistant no se encendió. Revisa Docker Desktop e inténtalo de nuevo."],
  ["Crie a sua conta do Home Assistant. Ela fica só neste computador. Guarde a senha: o Domus não a guarda.", "Create your Home Assistant account. It stays on this computer only. Keep the password: Domus does not store it.", "Crea tu cuenta de Home Assistant. Queda solo en este equipo. Guarda la contraseña: Domus no la guarda."],
  ["Seu nome", "Your name", "Tu nombre"],
  ["Usuário, em minúsculas e sem espaço", "Username, lowercase without spaces", "Usuario, en minúsculas y sin espacios"],
  ["Senha, 8 caracteres ou mais", "Password, 8 characters or more", "Contraseña, 8 caracteres o más"],
  ["Criar conta e conectar", "Create account and connect", "Crear cuenta y conectar"],
  ["Este Home Assistant já tem dono. Entre com a sua conta dele, de administrador, e eu crio o acesso sozinho. A senha não passa pelo Domus.", "This Home Assistant already has an owner. Sign in with your administrator account there and I create the access myself. The password does not go through Domus.", "Este Home Assistant ya tiene dueño. Entra con tu cuenta de administrador de allí y yo creo el acceso. La contraseña no pasa por Domus."],
  ["Entrar no Home Assistant", "Sign in to Home Assistant", "Entrar en Home Assistant"],
  ["Termine na janela que abriu.", "Finish in the window that opened.", "Termina en la ventana que se abrió."],
  ["Conectado. Agora escolha os aparelhos.", "Connected. Now choose the devices.", "Conectado. Ahora elige los aparatos."],
  ["Abrir o Home Assistant", "Open Home Assistant", "Abrir Home Assistant"],
  ["Desconectar", "Disconnect", "Desconectar"],
  ["Remover o acesso do Domus ao Home Assistant?", "Remove Domus access to Home Assistant?", "¿Quitar el acceso de Domus a Home Assistant?"],
  ["Marque o que o Domus pode ligar e desligar. Você pode mudar o nome falado e o cômodo.", "Tick what Domus may turn on and off. You can change the spoken name and the room.", "Marca lo que Domus puede encender y apagar. Puedes cambiar el nombre hablado y la habitación."],
  ["Autorizar os marcados", "Authorize selected", "Autorizar los marcados"],
  ["Pronto. Teste na Central: “ligue {0}”.", "Done. Try it in Home: “turn on {0}”.", "Listo. Pruébalo en Inicio: “enciende {0}”."],
  ["autorizado", "authorized", "autorizado"],
  ["Cuidado: pode mover ou aquecer algo. Marque só se tiver certeza.", "Careful: it may move or heat something. Tick it only if you are sure.", "Cuidado: puede mover o calentar algo. Márcalo solo si estás seguro."],
  ["Nenhuma luz ou tomada ainda. Adicione abaixo.", "No lights or plugs yet. Add them below.", "Todavía no hay luces ni enchufes. Agrégalos abajo."],
  ["Atualizar lista", "Refresh list", "Actualizar lista"],
  ["Procurar na rede da casa", "Search the home network", "Buscar en la red de la casa"],
  ["Procurando… leva uns segundos.", "Searching… it takes a few seconds.", "Buscando… tarda unos segundos."],
  ["Adicionar", "Add", "Agregar"],
  ["O Domus ainda não controla este tipo.", "Domus does not control this type yet.", "Domus todavía no controla este tipo."],
  ["Nada se anunciou na rede. Isso é comum em Sonoff e Tuya: escolha a marca abaixo.", "Nothing announced itself on the network. That is common with Sonoff and Tuya: choose the brand below.", "Nada se anunció en la red. Es común en Sonoff y Tuya: elige la marca abajo."],
  ["Daqui não consigo ver a rede da casa. Escolha a marca abaixo.", "I cannot see the home network from here. Choose the brand below.", "Desde aquí no puedo ver la red de la casa. Elige la marca abajo."],
  ["Ou escolha a marca", "Or choose the brand", "O elige la marca"],
  ["Outra marca", "Another brand", "Otra marca"],
  ["Nome da integração no Home Assistant, em minúsculas", "Integration name in Home Assistant, lowercase", "Nombre de la integración en Home Assistant, en minúsculas"],
  ["Continuar", "Continue", "Continuar"],
  ["Cancelar", "Cancel", "Cancelar"],
  ["Os dados vão só para o Home Assistant deste computador, que fala com a marca. O Domus não guarda nem registra.", "The data only goes to Home Assistant, which talks to the brand. Domus neither stores nor logs it.", "Los datos van solo a Home Assistant, que habla con la marca. Domus no los guarda ni registra."],
  ["{0} foi adicionado. Atualizei a lista.", "{0} was added. I refreshed the list.", "{0} fue agregado. Actualicé la lista."],
  ["Esta etapa precisa ser feita na página do Home Assistant. Ao terminar, clique em Atualizar lista.", "This step must be done on the Home Assistant page. When finished, click Refresh list.", "Este paso debe hacerse en la página de Home Assistant. Al terminar, haz clic en Actualizar lista."],
  ["O Home Assistant está trabalhando…", "Home Assistant is working…", "Home Assistant está trabajando…"],
  ["O Home Assistant não respondeu. Confira se ele está ligado.", "Home Assistant did not respond. Check that it is on.", "Home Assistant no respondió. Revisa que esté encendido."],
  ["O Home Assistant não aceita mais este acesso. Conecte de novo.", "Home Assistant no longer accepts this access. Connect again.", "Home Assistant ya no acepta este acceso. Conecta de nuevo."],
  ["O Home Assistant não confirmou a entrada. Tente de novo.", "Home Assistant did not confirm the sign-in. Try again.", "Home Assistant no confirmó la entrada. Inténtalo de nuevo."],
  ["O Home Assistant não criou o acesso. Tente de novo.", "Home Assistant did not create the access. Try again.", "Home Assistant no creó el acceso. Inténtalo de nuevo."],
  ["Este Home Assistant já tem uma conta. Use “Entrar no Home Assistant”.", "This Home Assistant already has an account. Use “Sign in to Home Assistant”.", "Este Home Assistant ya tiene una cuenta. Usa “Entrar en Home Assistant”."],
  ["O Home Assistant não tem esta integração, ou o pedido expirou. Comece de novo.", "Home Assistant does not have this integration, or the request expired. Start again.", "Home Assistant no tiene esta integración, o la solicitud venció. Empieza de nuevo."],
  ["O Home Assistant recusou os dados. Confira os campos.", "Home Assistant refused the data. Check the fields.", "Home Assistant rechazó los datos. Revisa los campos."],
  ["Entre no Home Assistant com uma conta de administrador e conecte de novo.", "Sign in to Home Assistant with an administrator account and connect again.", "Entra en Home Assistant con una cuenta de administrador y conecta de nuevo."],
  ["O Home Assistant não conseguiu continuar. Tente de novo.", "Home Assistant could not continue. Try again.", "Home Assistant no pudo continuar. Inténtalo de nuevo."],
  ["Conecte antes o Home Assistant.", "Connect Home Assistant first.", "Conecta antes Home Assistant."],
  ["Não consigo ligar por aqui. Use o comando mostrado na tela.", "I cannot start it from here. Use the command shown on the screen.", "No puedo encenderlo desde aquí. Usa el comando que aparece en la pantalla."],
  ["Use o endereço do Home Assistant na sua rede, como http://192.168.0.10:8123.", "Use the Home Assistant address on your network, such as http://192.168.0.10:8123.", "Usa la dirección de Home Assistant en tu red, como http://192.168.0.10:8123."],
  ["Não encontrei um Home Assistant nesse endereço.", "I did not find Home Assistant at that address.", "No encontré un Home Assistant en esa dirección."],
  ["O pedido de entrada expirou. Tente de novo.", "The sign-in request expired. Try again.", "La solicitud de entrada venció. Inténtalo de nuevo."],
  ["Um dos aparelhos não está mais no Home Assistant. Atualize a lista.", "One of the devices is no longer in Home Assistant. Refresh the list.", "Uno de los aparatos ya no está en Home Assistant. Actualiza la lista."],
];
// Os textos desta tela ficam aqui e entram no mesmo dicionário de i18n.js.
for (const words of HOUSE_WORDS) if (!exact.has(words[0])) exact.set(words[0], words);
translate(document.querySelector("[data-view=automation]"));

const housePanel = (() => {
  const box = el("house"), hub = node("section"), known = node("section"), add = node("section"), flowBox = node("div");
  flowBox.id = "houseFlow";
  const BRANDS = [["sonoff", "Sonoff (eWeLink)"], ["tuya", "Tuya / Smart Life / Positivo"], ["tplink", "TP-Link Tapo / Kasa"], ["hue", "Philips Hue"],
    ["shelly", "Shelly"], ["smartthings", "Samsung SmartThings"], ["lg_thinq", "LG ThinQ"], ["xiaomi_miio", "Xiaomi"], ["yeelight", "Yeelight"],
    ["broadlink", "BroadLink"], ["govee_light_local", "Govee"], ["esphome", "ESPHome"], ["wled", "WLED"], ["zha", "Zigbee (ZHA)"], ["mqtt", "MQTT"]];
  const STEPS = {starting: "Preparando…", docker: "Abrindo o Docker Desktop…", building: "Baixando e ligando o Home Assistant…",
    waiting: "Quase pronto: o Home Assistant está iniciando…"};
  const FAILED = {no_docker: "O Docker Desktop não está instalado. Instale em docker.com e tente de novo.",
    docker_failed: "O Docker Desktop não ficou pronto. Abra-o, espere e tente de novo.", failed: "O Home Assistant não ligou. Confira o Docker Desktop e tente de novo."};
  let turn = 0, home, flow = null, hint = "";
  box.append(hub, known, add);

  function input(label, attributes = {}, value = "") {
    const wrap = node("label", label), field = node(attributes.options ? "select" : "input");
    for (const [k, v] of Object.entries(attributes)) if (k !== "options" && v !== false) field.setAttribute(k, v === true ? "" : v);
    if (attributes.options) field.replaceChildren(...attributes.options.map(([v, l]) => new Option(l, v)));
    if (attributes.type === "checkbox") {
      wrap.className = "check";
      field.checked = !!value;
      wrap.prepend(field);
    } else {
      if (value !== null && value !== undefined && value !== "") field.value = value;
      wrap.append(field);
    }
    return [wrap, field];
  }
  function form(children, label, submit) {
    const f = node("form", "", "fields"), send = node("button", label, "accent"), line = node("div", "", "buttons full");
    f.autocomplete = "off";
    line.append(send);
    f.append(...children, line);
    f.onsubmit = async event => {
      event.preventDefault();
      send.disabled = true;
      try {
        await submit();
      } catch (err) {
        notice(err.message);
      } finally {
        send.disabled = false;
      }
    };
    return f;
  }
  const row = (...items) => {
    const line = node("div", "", "buttons");
    line.append(...items);
    return line;
  };
  function title(text, state = "", good = false) {
    const line = node("div", "", "line");
    line.append(node("h2", text), ...(state ? [node("span", state, "tag" + (good ? " good" : ""))] : []));
    return line;
  }
  function plain(name, lines, buttons) {
    const c = card(name, "", false, lines, buttons);
    c.querySelector(".tag").remove();
    return c;
  }
  function openHome(path = "") {
    window.open(home.open + path, "_blank", "noopener");
  }

  // ---- 1. central
  async function check() {
    const mine = turn;
    const found = await api("/ha/status");
    if (mine === turn) draw(found);
  }
  function draw(found) {
    home = found;
    const working = STEPS[found.starting], failed = FAILED[found.starting];
    const names = {off: "desligado", new: "falta criar a conta", login: "falta entrar", ready: "conectado"};
    const parts = [title("1. Central da casa (Home Assistant)", names[found.state], found.state === "ready")];
    known.hidden = add.hidden = found.state !== "ready";
    if (found.state === "ready") {
      parts.push(node("p", `${found.name} · ${found.version}`), row(button("Abrir o Home Assistant", () => openHome()),
        button("Desconectar", async () => {
          apply(await api("/settings", {...config, ha_token: "__DELETE__"}));
          await check();
        }, "Remover o acesso do Domus ao Home Assistant?")));
    } else {
      parts.push(node("p", "O Home Assistant é o programa que fala com as marcas de luzes e tomadas. Ele roda neste computador, e eu configuro para você."));
      if (found.state === "off") parts.push(...offline(found, working, failed));
      if (found.state === "new") parts.push(account());
      if (found.state === "login") parts.push(node("p", "Este Home Assistant já tem dono. Entre com a sua conta dele, de administrador, e eu crio o acesso sozinho. A senha não passa pelo Domus."),
        row(main(button("Entrar no Home Assistant", login))), ...(found.custom ? [] : [forgot()]));
      if (!working) parts.push(elsewhere(found));
    }
    hub.replaceChildren(...parts);
    if (found.state === "off" && working) again();
    if (found.state === "ready") Promise.all([list(), search()]).catch(err => notice(err.message));
  }
  function main(b) {
    b.classList.add("accent");
    return b;
  }
  function again() {
    const mine = turn;
    setTimeout(() => mine === turn && check().catch(() => mine === turn && again()), 3000);
  }
  function offline(found, working, failed) {
    if (working) {
      const now = node("p", working);
      now.setAttribute("role", "status");
      return [now];
    }
    const parts = failed ? [node("p", failed, "warn")] : [];
    if (found.can_start) parts.push(node("p", "Abre o Docker Desktop, se ele estiver fechado. Na primeira vez, baixa cerca de 1 GB e pode levar alguns minutos."),
      row(main(button("Ligar para mim", async () => {
        await api("/ha/start", {});
        await check();
      }))));
    else parts.push(node("p", "Na pasta do projeto, abra o PowerShell e execute:"), node("code", ".\\INICIAR.bat -Casa"));
    parts.push(row(button("Já liguei, procurar de novo", check)));
    return parts;
  }
  function forgot() {
    const more = node("details");
    more.append(node("summary", "Esqueci a senha do Home Assistant"),
      node("p", "Não precisa cadastrar tudo de novo. Na pasta do projeto, abra o PowerShell e execute o comando abaixo. Ele mostra o seu usuário e troca só a senha; os aparelhos ficam."),
      node("code", "powershell -ExecutionPolicy Bypass -File .\\NOVA-SENHA-CASA.ps1"));
    return more;
  }
  function elsewhere(found) {
    const more = node("details"), [wrap, field] = input("Endereço na sua rede", {type: "url", placeholder: "http://192.168.0.10:8123", required: true});
    more.append(node("summary", "Já tenho um Home Assistant em outro aparelho"),
      form([wrap], "Usar este endereço", async () => draw(await api("/ha/address", {url: field.value.trim()}))));
    if (found.custom) more.append(row(button("Voltar ao deste computador", async () => draw(await api("/ha/address", {url: ""})))));
    return more;
  }
  function account() {
    const [a, name] = input("Seu nome", {maxlength: 60, required: true, autocomplete: "name"});
    const [b, user] = input("Usuário, em minúsculas e sem espaço", {pattern: "[a-z0-9_.\\-]{2,40}", required: true, autocomplete: "username"});
    const [c, secret] = input("Senha, 8 caracteres ou mais", {type: "password", minlength: 8, maxlength: 128, required: true, autocomplete: "new-password"});
    const f = form([a, b, c], "Criar conta e conectar", async () => {
      const found = await api("/ha/setup", {name: name.value.trim(), username: user.value, password: secret.value,
        time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone || "America/Sao_Paulo"});
      secret.value = "";
      await connected(found);
    });
    f.prepend(node("p", "Crie a sua conta do Home Assistant. Ela fica só neste computador. Guarde a senha: o Domus não a guarda.", "full"));
    return f;
  }
  async function connected(found) {
    apply(await api("/settings"));
    notice("Conectado. Agora escolha os aparelhos.");
    draw(found);
  }
  async function login() {
    const page = window.open("", "domus-ha", "width=520,height=720");
    const {url} = await api("/ha/login", {});
    if (page) page.location = url;
    else window.open(url, "_blank");
    notice("Termine na janela que abriu.");
  }
  new BroadcastChannel("domus-ha").onmessage = async ({data}) => {
    if (!token || !data?.code || !data?.state) return;
    try {
      await connected(await api("/ha/connect", {code: data.code, state: data.state}));
    } catch (err) {
      notice(err.message);
    }
  };

  // ---- 2. aparelhos do Home Assistant
  async function list() {
    const mine = turn, found = await api("/ha/devices");
    if (mine !== turn) return;
    waiting = found.waiting;
    drawFound();
    const parts = [title("2. Aparelhos que já conheço")], picks = [];
    if (!found.devices.length) parts.push(node("p", "Nenhuma luz ou tomada ainda. Adicione abaixo."));
    else parts.push(node("p", "Marque o que o Domus pode ligar e desligar. Você pode mudar o nome falado e o cômodo."));
    const cards = node("div", "", "cards");
    for (const d of found.devices) {
      const saved = registry.entities.find(e => e.entity_id === d.entity_id), c = node("section", "", "card");
      const [tick, on] = input(d.name, {type: "checkbox"}, d.authorized || !d.careful);
      const [a, name] = input("Nome falado", {maxlength: 60, required: true}, saved?.name || d.name);
      const [b, room] = input("Cômodo", {maxlength: 60}, saved?.room || d.room);
      if (d.authorized) tick.append(node("span", "autorizado", "tag good"));
      c.append(tick, ...(d.careful ? [node("p", "Cuidado: pode mover ou aquecer algo. Marque só se tiver certeza.", "warn")] : []),
        ...(d.brand ? [node("p", d.brand)] : []), a, b);
      cards.append(c);
      picks.push({on, name, room, entity_id: d.entity_id});
    }
    const save = main(button("Autorizar os marcados", async () => {
      const items = picks.filter(p => p.on.checked && p.name.value.trim()).map(p => ({entity_id: p.entity_id, name: p.name.value.trim(), room: p.room.value.trim()}));
      if (!items.length) return;
      render(await api("/ha/authorize", {items}));
      apply(await api("/settings"));
      await list();
      notice(t("Pronto. Teste na Central: “ligue {0}”.").replace("{0}", () => items[0].name));
    }));
    parts.push(cards, row(...(found.devices.length ? [save] : []), button("Atualizar lista", list)));
    known.replaceChildren(...parts);
  }

  // ---- 3. novos
  let waiting = [], nearby = null, news;
  function search() {
    const pick = input("Ou escolha a marca", {options: [["", "—"], ...BRANDS, ["other", t("Outra marca")]]});
    const other = input("Nome da integração no Home Assistant, em minúsculas", {pattern: "[a-z0-9_]{2,60}", placeholder: "switchbot"});
    other[0].hidden = true;
    pick[1].onchange = () => (other[0].hidden = pick[1].value !== "other");
    news = node("div");
    add.replaceChildren(title("3. Adicionar aparelhos"), row(button("Procurar na rede da casa", scan)), news,
      form([pick[0], other[0]], "Continuar", async () => {
        const domain = pick[1].value === "other" ? other[1].value.trim() : pick[1].value;
        if (domain) await begin(domain);
      }), flowBox);
    drawFound();
    return nearby ? undefined : scan();
  }
  async function scan() {
    const mine = turn;
    news.replaceChildren(node("p", "Procurando… leva uns segundos."));
    const found = await api("/ha/radar");
    if (mine !== turn) return;
    nearby = found;
    drawFound();
  }
  function drawFound() {
    if (!news || (!nearby && !waiting.length)) return;
    const cards = node("div", "", "cards"), seen = new Set(waiting.map(w => w.domain));
    cards.append(...waiting.map(w => plain(w.brand, [w.name], [button("Adicionar", () => run(() => api("/ha/flows/" + w.flow_id)))])),
      ...(nearby?.found || []).filter(d => !seen.has(d.domain) || !d.domain).map(d => plain(d.brand,
        [[d.name, d.ip].filter(Boolean).join(" · "), d.control ? "" : d.brand === "Home Assistant" ? "" : "O Domus ainda não controla este tipo."],
        d.control ? [button("Adicionar", () => begin(d.domain, d.ip))] : [])));
    const empty = !(nearby?.found || []).some(d => d.control) && !waiting.length && nearby;
    news.replaceChildren(cards, ...(empty ? [node("p", nearby.sees ? "Nada se anunciou na rede. Isso é comum em Sonoff e Tuya: escolha a marca abaixo." : "Daqui não consigo ver a rede da casa. Escolha a marca abaixo.")] : []));
  }
  async function begin(domain, ip = "") {
    hint = ip;
    await drop();
    await run(() => api("/ha/flows", {domain}));
  }
  async function drop() {
    const old = flow;
    flow = null;
    flowBox.replaceChildren();
    if (old) await api("/ha/flows/" + old, undefined, "DELETE").catch(() => {});
  }
  // Cada etapa da integração vem do Home Assistant: formulário, menu, fim ou algo que só ele sabe mostrar.
  async function run(next) {
    const mine = turn;
    flowBox.replaceChildren(node("p", "O Home Assistant está trabalhando…"));
    let step;
    try {
      step = await next();
    } catch (err) {
      flowBox.replaceChildren();
      flow = null;
      throw err;
    }
    if (mine !== turn) return;
    flow = ["done", "stop"].includes(step.kind) ? null : step.flow_id;
    const answer = data => run(() => api("/ha/flows/" + step.flow_id, {data}));
    const parts = [node("h3", step.brand)];
    for (const text of [step.title, step.text]) if (text && text !== step.brand) parts.push(node("p", text));
    if (step.kind === "done") {
      flowBox.replaceChildren();
      hint = "";
      await pause(2500); // os aparelhos aparecem um pouco depois da integração
      await list();
      return notice(t("{0} foi adicionado. Atualizei a lista.").replace("{0}", () => step.brand));
    }
    if (step.kind === "form") {
      const fields = step.fields.map(f => {
        const start = f.value ?? (["host", "ip_address", "ip"].includes(f.name) ? hint : "");
        const [wrap, field] = f.type === "many" || f.type === "select" ? input(f.label, {options: f.options, multiple: f.type === "many", required: f.required && f.type !== "many"}, f.type === "many" ? "" : start)
          : input(f.label, {type: f.type, required: f.required && f.type !== "checkbox", step: f.type === "number" && "any", autocomplete: f.type === "password" ? "new-password" : "off"}, start);
        if (f.type === "many") for (const o of field.options) o.selected = (f.value || []).includes(o.value);
        if (step.errors[f.name]) wrap.append(node("span", step.errors[f.name], "warn"));
        return {f, wrap, field};
      });
      if (step.errors.base) parts.push(node("p", step.errors.base, "warn"));
      parts.push(form(fields.map(x => x.wrap), "Continuar", async () => {
        const data = {};
        for (const {f, field} of fields) {
          if (f.type === "checkbox") data[f.name] = field.checked;
          else if (f.type === "many") data[f.name] = [...field.selectedOptions].map(o => o.value);
          else if (field.value !== "") data[f.name] = f.type === "number" ? Number(field.value) : field.value;
        }
        await answer(data);
      }));
      if (fields.some(x => x.f.type === "password")) parts.push(node("p", "Os dados vão só para o Home Assistant deste computador, que fala com a marca. O Domus não guarda nem registra.", "meta"));
    }
    if (step.kind === "menu") parts.push(row(...step.options.map(([key, label]) => button(label, () => answer({next_step_id: key})))));
    if (step.kind === "link") parts.push(node("p", "Esta etapa precisa ser feita na página do Home Assistant. Ao terminar, clique em Atualizar lista."),
      row(button("Abrir o Home Assistant", () => openHome("/config/integrations/dashboard/add?domain=" + encodeURIComponent(step.domain)))));
    if (step.kind === "wait") {
      parts.push(node("p", "O Home Assistant está trabalhando…"));
      setTimeout(() => mine === turn && flow === step.flow_id && run(() => api("/ha/flows/" + step.flow_id)).catch(err => notice(err.message)), 2000);
    }
    if (step.kind !== "stop") parts.push(row(button("Cancelar", drop)));
    flowBox.replaceChildren(...parts);
    flowBox.scrollIntoView({block: "nearest"});
  }

  for (const b of document.querySelectorAll("[data-go]"))
    b.addEventListener("click", () => {
      turn++;
      if (b.dataset.go !== "automation") return void drop();
      hub.replaceChildren(title("1. Central da casa (Home Assistant)", "Verificando…"));
      known.hidden = add.hidden = true;
      nearby = null;
      check().catch(err => notice(err.message));
    });
  return {check};
})();
