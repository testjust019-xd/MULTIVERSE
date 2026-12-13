// Interface V1 : liste des jeux, lecteur (image, son, clavier), sauvegarde d'état.
// Même protocole que spike/stream_spike.py, décrit en tête de core/app/session.py.
const $ = (id) => document.getElementById(id);
const list = $("games");
const statusEl = $("status");
const canvas = $("screen");
const g = canvas.getContext("2d");

const KEYMAP = {
  ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right",
  KeyX: "a", KeyZ: "b", KeyS: "x", KeyA: "y",
  Enter: "start", ShiftLeft: "select", ShiftRight: "select", KeyQ: "l", KeyW: "r",
};

let ws = null;
let audioCtx = null;
let nextTime = 0;
let primed = false;
let pending = 0;
let drawChain = Promise.resolve();
let padTimer = null;
const audioStats = { received: 0, played: 0, skipped: 0, rate: 0, error: "" };
// Une touche est « appuyée » si le clavier OU la manette l'appuie ; on n'envoie que les changements.
const sources = { keyboard: new Set(), pad: new Set() };
const sent = new Set();

function update(source, name, down) {
  sources[source][down ? "add" : "delete"](name);
  const effective = sources.keyboard.has(name) || sources.pad.has(name);
  if (effective !== sent.has(name)) {
    if (effective) sent.add(name);
    else sent.delete(name);
    send(`b:${name}:${effective ? 1 : 0}`);
  }
}

function setStatus(text) {
  statusEl.textContent = text;
}

// --- consoles et moteurs -----------------------------------------------------------------------

async function loadConsoles() {
  const root = $("platforms");
  try {
    const response = await fetch("/api/consoles");
    if (!response.ok) throw new Error("console registry unavailable");
    const data = await response.json();
    root.textContent = "";

    const addCard = (nameText, engineText, stateText, ready = false) => {
      const card = document.createElement("article");
      card.className = "platform";
      const name = document.createElement("strong");
      name.textContent = nameText;
      const engine = document.createElement("small");
      engine.textContent = engineText;
      const state = document.createElement("small");
      state.textContent = stateText;
      state.style.display = "block";
      state.style.marginTop = "5px";
      state.style.color = ready ? "#75dfb0" : "#f3c77a";
      card.append(name, engine, state);
      root.append(card);
    };

    for (const consoleInfo of data.consoles || []) {
      addCard(
        consoleInfo.name,
        consoleInfo.short_name + " · " + consoleInfo.engine,
        consoleInfo.core_installed ? "Moteur détecté : " + consoleInfo.core : "Moteur à installer",
        Boolean(consoleInfo.core_installed)
      );
    }

    const externalEngines = data.external_engines || [];
    for (const consoleInfo of data.external_consoles || []) {
      const engineList = (consoleInfo.engine_candidates || []).join(" / ");
      const engine = externalEngines.find((item) => item.platforms.includes(consoleInfo.id));
      let state;
      if (engine && engine.installed) {
        state = engine.name + " détecté · lancement local disponible après activation";
      } else if (consoleInfo.status === "research_required") {
        state = "Recherche nécessaire · non jouable dans MULTIVERSE";
      } else {
        state = "Intégration moteur à réaliser · moteur non détecté";
      }
      addCard(
        consoleInfo.name,
        consoleInfo.short_name + " · " + (engineList || "Moteur à étudier"),
        state,
        Boolean(engine && engine.installed)
      );
    }

    const ps3Ready = Boolean(data.ps3 && data.ps3.installed);
    addCard(
      "Sony PlayStation 3",
      "PS3 · RPCS3",
      ps3Ready ? "RPCS3 détecté · intégration locale séparée" : "RPCS3 non détecté",
      ps3Ready
    );

    const ready = (data.consoles || []).filter((item) => item.core_installed).length;
    const libretroCount = (data.consoles || []).length;
    const externalCount = (data.external_consoles || []).length;
    $("console-status").textContent = ready + " moteur(s) Libretro détecté(s) sur " +
      libretroCount + " systèmes ; " + externalCount +
      " plateformes externes répertoriées. Détection ≠ compatibilité validée.";
  } catch (err) {
    root.textContent = "";
    $("console-status").textContent = "Impossible de charger l'état des consoles.";
  }
}

// --- gestion locale PlayStation 3 / RPCS3 -----------------------------------------------------

async function loadPs3Status() {
  const label = $("ps3-status");
  try {
    const response = await fetch("/api/ps3/status");
    if (!response.ok) throw new Error("status unavailable");
    const data = await response.json();
    const installed = Boolean(data.installation && data.installation.installed);
    $("ps3-launch").disabled = !installed || !data.enabled || data.running;
    $("ps3-stop").disabled = !data.running || !data.enabled;
    if (!installed) {
      label.textContent = "RPCS3 non détecté. Configure MV_RPCS3 ou installe RPCS3 séparément.";
    } else if (!data.enabled) {
      label.textContent = "RPCS3 détecté : " + data.installation.executable +
        ". Lancement désactivé par défaut : active MV_ENABLE_PS3_LAUNCH=1 sur le serveur local.";
    } else if (data.running) {
      label.textContent = "RPCS3 en cours · PID " + data.pid + " · cible : " + (data.game || "inconnue");
    } else {
      label.textContent = "RPCS3 prêt · " + data.installation.executable + ". Aucun jeu lancé.";
    }
  } catch (err) {
    label.textContent = "État RPCS3 indisponible depuis cette connexion.";
    $("ps3-launch").disabled = true;
    $("ps3-stop").disabled = true;
  }
}

async function launchPs3() {
  const gamePath = $("ps3-game-path").value.trim();
  if (!gamePath) {
    $("ps3-status").textContent = "Indique le chemin local du jeu PS3.";
    return;
  }
  $("ps3-launch").disabled = true;
  $("ps3-status").textContent = "Demande de lancement RPCS3…";
  try {
    const response = await fetch("/api/ps3/launch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ game_path: gamePath })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Lancement refusé.");
    $("ps3-status").textContent = "RPCS3 démarré · PID " + data.pid +
      ". Le jeu s'ouvre sur le PC, pas encore dans le lecteur web.";
    await loadPs3Status();
  } catch (err) {
    $("ps3-status").textContent = "Lancement impossible : " + err.message;
    await loadPs3Status();
  }
}

async function stopPs3() {
  $("ps3-stop").disabled = true;
  try {
    const response = await fetch("/api/ps3/stop", { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Arrêt refusé.");
    $("ps3-status").textContent = "RPCS3 arrêté.";
  } catch (err) {
    $("ps3-status").textContent = "Arrêt impossible : " + err.message;
  }
  await loadPs3Status();
}

$("ps3-launch").addEventListener("click", launchPs3);
$("ps3-stop").addEventListener("click", stopPs3);
$("ps3-refresh").addEventListener("click", loadPs3Status);

// --- catalogue éditorial ----------------------------------------------------------------------

let catalogGames = [];

function renderCatalog(query = "") {
  const root = $("catalog");
  const term = query.trim().toLocaleLowerCase();
  const filtered = catalogGames.filter((game) =>
    [game.title, game.year, ...game.genres, ...game.platforms].join(" ").toLocaleLowerCase().includes(term)
  );
  root.textContent = "";
  for (const game of filtered) {
    const card = document.createElement("article");
    card.className = "catalog-card";
    const cover = document.createElement("div");
    cover.className = "catalog-cover";
    const fallback = () => {
      const node = document.createElement("div");
      node.className = "cover-fallback";
      node.textContent = game.title;
      cover.append(node);
    };
    if (game.cover_url) {
      const image = document.createElement("img");
      image.src = game.cover_url;
      image.alt = "Illustration communautaire de " + game.title;
      image.loading = "lazy";
      image.referrerPolicy = "no-referrer";
      image.onerror = () => { image.remove(); fallback(); };
      cover.append(image);
    } else fallback();
    const info = document.createElement("div");
    info.className = "catalog-info";
    const title = document.createElement("h3");
    title.textContent = game.title;
    const meta = document.createElement("div");
    meta.className = "catalog-meta";
    meta.textContent = game.year + " · " + game.genres.join(" / ");
    const description = document.createElement("p");
    description.className = "catalog-description";
    description.textContent = game.description;
    const platforms = document.createElement("div");
    platforms.className = "platform-tags";
    for (const platform of game.platforms) {
      const tag = document.createElement("span");
      tag.className = "platform-tag";
      tag.textContent = platform;
      platforms.append(tag);
    }
    const state = document.createElement("div");
    state.className = "catalog-status";
    state.textContent = "Catalogue · non installé dans MULTIVERSE";
    info.append(title, meta, description, platforms, state);
    card.append(cover, info);
    root.append(card);
  }
  $("catalog-status").textContent = filtered.length
    ? filtered.length + " jeu(x) dans le catalogue. Une fiche catalogue ne signifie pas que le jeu est installé ou pris en charge."
    : "Aucun jeu ne correspond à cette recherche.";
}

async function loadCatalog() {
  try {
    const response = await fetch("/api/catalog");
    if (!response.ok) throw new Error("catalogue unavailable");
    const data = await response.json();
    catalogGames = data.games || [];
    renderCatalog($("catalog-search").value);
  } catch (err) {
    $("catalog-status").textContent = "Le catalogue est momentanément indisponible.";
  }
}

$("catalog-search").addEventListener("input", (event) => renderCatalog(event.target.value));

// --- progression XP ---------------------------------------------------------------------------

async function loadProfile() {
  try {
    const [profileResponse, progressResponse] = await Promise.all([
      fetch("/api/profile"), fetch("/api/progress")
    ]);
    if (!profileResponse.ok || !progressResponse.ok) return;
    const profile = await profileResponse.json();
    const progress = await progressResponse.json();
    $("xp-level").textContent = profile.level;
    $("xp-total").textContent = profile.xp.toLocaleString("fr-FR");
    $("xp-games").textContent = profile.games_played;
    $("xp-sessions").textContent = profile.sessions;
    $("xp-hours").textContent = (profile.total_seconds / 3600).toFixed(1).replace(".", ",") + " h";
    $("xp-next").textContent = profile.level_xp + " / " + profile.next_level_xp + " XP vers le niveau suivant";
    $("xp-fill").style.width = (profile.level_xp / profile.next_level_xp * 100) + "%";
    $("xp-progress").setAttribute("aria-valuenow", profile.level_xp);
    const items = $("xp-game-list");
    items.textContent = "";
    if (!progress.games.length) {
      const empty = document.createElement("li");
      empty.className = "muted";
      empty.textContent = "Tes statistiques apparaîtront après tes premières parties.";
      items.append(empty);
    } else {
      for (const game of progress.games.slice(0, 5)) {
        const item = document.createElement("li");
        const label = document.createElement("strong");
        label.textContent = game.game_name + " · " + game.console;
        const value = document.createElement("span");
        value.textContent = game.xp + " XP";
        item.append(label, value);
        items.append(item);
      }
    }
  } catch (err) {
    console.warn("Progression XP indisponible", err);
  }
}

// --- liste des jeux ---------------------------------------------------------------------------

async function loadGames() {
  try {
    const res = await fetch("/api/games");
    const data = await res.json();
    list.textContent = "";
    $("empty").style.display = data.games.length === 0 ? "block" : "none";
    if (data.games.length === 0) {
      setStatus("Aucun jeu trouvé. Mets tes fichiers dans le dossier games/.");
      return;
    }
    if (!data.games.some((game) => game.playable)) {
      setStatus("Aucun cœur libretro trouvé : mets un fichier *_libretro.so dans le dossier cores/ (voir le README).");
    }
    for (const game of data.games) {
      const li = document.createElement("li");
      const name = document.createElement("span");
      name.className = "name";
      name.textContent = game.name;
      const consoleName = document.createElement("span");
      consoleName.className = "console";
      consoleName.textContent = game.console;
      const button = document.createElement("button");
      button.textContent = "Jouer";
      button.disabled = !game.playable;
      button.title = game.playable
        ? "Cœur détecté : " + game.core + ". Le format sera vérifié au chargement."
        : "Aucun cœur libretro détecté pour cette console";
      button.onclick = () => play(game);
      const engine = document.createElement("span");
      engine.className = "console";
      engine.textContent = game.core ? "Moteur : " + game.core : "Moteur manquant";
      li.append(name, consoleName, engine, button);
      list.append(li);
    }
  } catch (err) {
    setStatus("Impossible de joindre le serveur.");
  }
}

// --- partie -----------------------------------------------------------------------------------

function play(game) {
  if (ws) return;
  setStatus("Lancement…");
  $("title").textContent = game.name;
  $("library").style.display = "none";
  $("player").style.display = "block";

  audioCtx = new AudioContext();
  audioCtx.resume().catch(() => {});
  primed = false;
  pending = 0;

  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/play/${encodeURI(game.id)}`);
  ws.binaryType = "arraybuffer";
  ws.onmessage = onMessage;
  ws.onerror = () => setStatus("Connexion au serveur impossible.");
  ws.onclose = endGame;
  padTimer = setInterval(pollGamepad, 16);
  Object.assign(audioStats, { received: 0, played: 0, skipped: 0, rate: 0, error: "" });
  audioTimer = setInterval(showAudio, 500);
}

let audioTimer = null;
function showAudio() {
  const s = audioStats;
  $("audioinfo").textContent =
    `Son : ${audioCtx ? audioCtx.state : "-"} | reçus ${s.received}, joués ${s.played}, ignorés ${s.skipped}` +
    ` | ${s.rate} Hz | contexte ${audioCtx ? audioCtx.sampleRate : "-"} Hz${s.error ? " | ERREUR " + s.error : ""}`;
}

function endGame() {
  const wasPlaying = ws !== null;
  ws = null;
  clearInterval(padTimer);
  clearInterval(audioTimer);
  sources.keyboard.clear();
  sources.pad.clear();
  sent.clear();
  if (audioCtx) audioCtx.close().catch(() => {});
  audioCtx = null;
  $("player").style.display = "none";
  $("library").style.display = "block";
  if (wasPlaying && !statusEl.textContent.startsWith("Erreur")) setStatus("Partie terminée.");
  loadGames();
  loadProfile();
}

function onMessage(ev) {
  if (typeof ev.data === "string") {
    const msg = JSON.parse(ev.data);
    if (msg.event === "started") setStatus("En jeu.");
    else if (msg.event === "saved") setStatus("État sauvegardé.");
    else if (msg.event === "loaded") setStatus("État chargé.");
    else if (msg.event === "error") setStatus(`Erreur : ${msg.message}`);
    return;
  }
  const kind = new DataView(ev.data).getUint8(0);
  if (kind === 1) drawFrame(ev.data);
  else if (kind === 2) playAudio(ev.data);
}

function drawFrame(buffer) {
  if (pending > 2) return; // le navigateur est en retard : on saute une image plutôt que d'accumuler
  pending++;
  drawChain = drawChain.then(async () => {
    try {
      const bmp = await createImageBitmap(new Blob([buffer.slice(6)], { type: "image/jpeg" }));
      if (canvas.width !== bmp.width || canvas.height !== bmp.height) {
        canvas.width = bmp.width;
        canvas.height = bmp.height;
      }
      g.drawImage(bmp, 0, 0);
      bmp.close();
    } finally {
      pending--;
    }
  });
}

function playAudio(buffer) {
  audioStats.received++;
  try {
    playAudioChunk(buffer);
  } catch (err) {
    audioStats.error = String(err);
  }
}

function playAudioChunk(buffer) {
  if (!audioCtx || audioCtx.state !== "running") return void audioStats.skipped++; // son bloqué : on n'accumule rien
  const view = new DataView(buffer);
  const rate = view.getUint32(1);
  audioStats.rate = rate;
  const channels = view.getUint8(5);
  const pcm = new Int16Array(buffer.slice(6));
  const frames = Math.floor(pcm.length / channels);
  const now = audioCtx.currentTime;
  if (!primed || nextTime < now) {
    nextTime = now + 0.06;
    primed = true;
  }
  if (nextTime - now > 0.3) return void audioStats.skipped++; // trop d'avance : on jette
  const buf = audioCtx.createBuffer(channels, frames, rate);
  for (let c = 0; c < channels; c++) {
    const data = buf.getChannelData(c);
    for (let i = 0; i < frames; i++) data[i] = pcm[i * channels + c] / 32768;
  }
  const src = audioCtx.createBufferSource();
  src.buffer = buf;
  src.connect(audioCtx.destination);
  src.start(nextTime);
  nextTime += frames / rate;
  audioStats.played++;
}

// --- touches et boutons ------------------------------------------------------------------------

function send(text) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(text);
}

window.addEventListener("keydown", (e) => {
  const name = KEYMAP[e.code];
  if (!ws) return;
  if (audioCtx && audioCtx.state !== "running") audioCtx.resume().catch(() => {});
  if (!name) return;
  e.preventDefault();
  if (!e.repeat) update("keyboard", name, true);
});

window.addEventListener("keyup", (e) => {
  const name = KEYMAP[e.code];
  if (!ws || !name) return;
  e.preventDefault();
  update("keyboard", name, false);
});

// --- manette (Gamepad API, disposition standard) -----------------------------------------------

const PAD_BUTTONS = {
  0: "b", 1: "a", 2: "y", 3: "x", 4: "l", 5: "r", 8: "select", 9: "start",
  12: "up", 13: "down", 14: "left", 15: "right",
};

function pollGamepad() {
  const pads = navigator.getGamepads ? [...navigator.getGamepads()] : [];
  const pad = pads.find((p) => p && p.connected);
  const down = new Set();
  if (pad) {
    pad.buttons.forEach((button, i) => {
      if (PAD_BUTTONS[i] && button.pressed) down.add(PAD_BUTTONS[i]);
    });
    const x = pad.axes[0] || 0;
    const y = pad.axes[1] || 0;
    if (x < -0.5) down.add("left");
    if (x > 0.5) down.add("right");
    if (y < -0.5) down.add("up");
    if (y > 0.5) down.add("down");
  }
  for (const name of new Set([...sources.pad, ...down])) update("pad", name, down.has(name));
}

window.addEventListener("gamepadconnected", (e) => {
  if (ws) setStatus(`Manette détectée : ${e.gamepad.id}`);
});

$("save").onclick = () => send("save");
$("load").onclick = () => send("load");
$("stop").onclick = () => { if (ws) ws.close(); };

loadConsoles();
loadPs3Status();
loadGames();
loadProfile();
loadCatalog();
