const byId = id => document.getElementById(id);
const letters = byId("letters");
const difficulty = byId("difficulty");
const newGame = byId("new-game");
const errorMessage = byId("error");
let game = null;
let busy = false;

function render() {
  byId("pattern").textContent = game?.pattern ?? "—";
  byId("remaining").textContent = game?.remaining_guesses ?? "—";
  byId("guessed").textContent = game?.guessed_letters.join(", ") || "—";
  byId("incorrect").textContent = game?.incorrect_letters.join(", ") || "—";

  const status = byId("status");
  if (!game) status.textContent = "Choose a difficulty and start a new game.";
  else if (game.status === "won") status.textContent = "You won! The word was " + game.word + ".";
  else if (game.status === "lost") status.textContent = "Out of guesses. The word was " + game.word + ".";
  else status.textContent = game.difficulty + " game in progress.";

  const misses = game?.incorrect_letters.length ?? 0;
  document.querySelectorAll("[data-part]").forEach((part, i) => {
    part.toggleAttribute("hidden", i >= misses);
  });
  byId("figure-title").textContent = "Hangman drawing with " + misses + " of 6 parts";
  for (const button of letters.children) {
    button.disabled = busy || game?.status !== "playing" || game.guessed_letters.includes(button.value);
  }
  newGame.disabled = difficulty.disabled = busy;
}

async function request(path, body) {
  const options = body ? {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)
  } : {};
  const response = await fetch(path, options);
  if (!response.ok) {
    const details = await response.json().catch(() => ({}));
    const error = new Error(details.error || "The server could not complete the request.");
    error.status = response.status;
    throw error;
  }
  return response.json();
}

async function play(letter) {
  if (busy) return;
  if (letter && (game?.status !== "playing" || game.guessed_letters.includes(letter))) return;
  busy = true;
  errorMessage.textContent = "";
  render();
  const path = letter ? "/api/games/" + game.game_id : "/api/games";
  try {
    game = letter
      ? await request(path + "/guess", {letter})
      : await request(path, {difficulty: difficulty.value.toLowerCase()});
  } catch (error) {
    if (letter && error.status === 404) {
      game = null;
      errorMessage.textContent = "This game no longer exists. Select New Game to play again.";
    } else {
      errorMessage.textContent = error.status ? error.message : "Connection failed. Check your connection and try again.";
      // A guess can reach Flask even if its response is lost.
      if (letter) {
        try {
          game = await request(path);
        } catch (refreshError) {
          if (refreshError.status === 404) {
            game = null;
            errorMessage.textContent = "This game no longer exists. Select New Game to play again.";
          }
        }
      }
    }
  } finally {
    busy = false;
    render();
  }
}

for (const letter of "abcdefghijklmnopqrstuvwxyz") {
  const button = document.createElement("button");
  button.value = letter;
  button.textContent = letter.toUpperCase();
  button.addEventListener("click", () => play(letter));
  letters.append(button);
}
newGame.addEventListener("click", () => play());
document.addEventListener("keydown", event => {
  if (event.metaKey || event.ctrlKey || event.altKey || event.repeat || event.isComposing) return;
  if (event.target.closest("select, input, textarea, [contenteditable=true]")) return;
  if (/^[a-z]$/i.test(event.key)) play(event.key.toLowerCase());
});
render();
