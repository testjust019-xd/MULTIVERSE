// Interface V1 : liste des jeux et bouton Jouer.
// Le lecteur (image, son, clavier, manette) s'écrit après le test de faisabilité.
const list = document.getElementById("games");
const status = document.getElementById("status");

function setStatus(text) {
  status.textContent = text;
}

function play(game) {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws/play/${encodeURI(game.id)}`);
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.error) setStatus(`${game.name} : ${msg.error}`);
  };
  ws.onerror = () => setStatus("Connexion au serveur impossible.");
}

async function load() {
  try {
    const res = await fetch("/api/games");
    const data = await res.json();
    if (data.games.length === 0) {
      setStatus("Aucun jeu trouvé. Mets tes fichiers dans le dossier games/.");
      return;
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
      button.onclick = () => play(game);
      li.append(name, consoleName, button);
      list.append(li);
    }
  } catch (err) {
    setStatus("Impossible de joindre le serveur.");
  }
}

load();
