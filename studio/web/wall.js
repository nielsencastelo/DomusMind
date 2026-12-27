/* Câmeras da casa, todas ao vivo na Central. O navegador não abre RTSP: cada quadro vem de /live, um atrás do outro. */
window.wallPanel = (() => {
  const box = el("wall"), grid = el("wallGrid"), go = el("wallGo"), tiles = new Map();
  let on = false;
  const wanted = () => localStorage.getItem("domus_wall") === "on"; // só liga por clique; depois, lembra
  const here = () => Boolean(token) && !document.querySelector(".screen[data-view=desk]").hidden;
  function tile(cam) {
    const f = node("button", "", "tile"), img = node("img"), name = node("b", cam.name), note = node("span", "Conectando…", "meta");
    f.type = "button";
    f.dataset.camera = cam.id;
    f.setAttribute("aria-pressed", "false");
    f.title = t("Ampliar ou reduzir");
    img.alt = "";
    img.hidden = true;
    name.setAttribute("translate", "no");
    f.append(img, name, note);
    f.onclick = () => {
      const big = !f.classList.contains("big");
      for (const x of tiles.values()) x.f.classList.toggle("big", x.f === f && big), x.f.setAttribute("aria-pressed", String(x.f === f && big));
    };
    return { cam, f, img, note };
  }
  async function follow(x) {
    let last = 0;
    while (on && tiles.get(x.cam.id) === x) {
      if (document.hidden) { await pause(1000); continue; }
      try {
        const shot = await api("/live?camera_id=" + encodeURIComponent(x.cam.id) + "&after=" + last);
        if (!on || tiles.get(x.cam.id) !== x) return;
        last = shot.number;
        x.img.src = "data:image/jpeg;base64," + shot.image;
        x.img.hidden = false;
        x.f.classList.remove("off");
        x.note.textContent = t("Ao vivo") + (shot.simulated ? t(" (simulada)") : "");
        await pause(x.f.classList.contains("big") ? 60 : 250);
      } catch (err) {
        last = 0;
        x.img.hidden = true; // imagem velha pareceria a de agora
        x.f.classList.add("off");
        x.note.textContent = err.message;
        await pause(8000);
      }
    }
  }
  function draw() {
    const cams = registry.cameras || [];
    box.hidden = !cams.length;
    on = here() && wanted() && cams.length > 0;
    go.textContent = on ? "Parar imagens" : "Ver todas ao vivo";
    grid.hidden = !on;
    for (const [id, x] of tiles) if (!on || !cams.some(c => c.id === id && c.name === x.cam.name)) tiles.delete(id), x.f.remove();
    if (!on) return;
    for (const c of cams)
      if (!tiles.has(c.id)) {
        const x = tile(c);
        tiles.set(c.id, x);
        grid.append(x.f);
        void follow(x);
      }
  }
  go.onclick = () => {
    localStorage.setItem("domus_wall", on ? "off" : "on");
    draw();
  };
  return {
    draw,
    /** Marca as câmeras que o Domus acabou de olhar. */
    looked(ids) {
      for (const [id, x] of tiles) x.f.classList.toggle("looked", ids.includes(id));
    },
  };
})();
