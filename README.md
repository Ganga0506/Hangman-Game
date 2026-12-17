# Hangman

[Play Hangman on Render](https://hangman-game-q8pt.onrender.com/)

Play Hangman in a browser against a Flask server. Choose Easy, Medium, or Hard, then click letters or type them. A correct guess reveals every matching position. Each distinct miss adds one part to the drawing. Reveal the word before the sixth miss to win.

## Run locally

These commands use a macOS or Linux shell. Have Git, Python 3.10 or newer with `venv` and pip, and a web browser installed. The API examples also use curl.

```sh
git clone https://github.com/Ganga0506/Hangman-Game.git
cd Hangman-Game
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app server run --port 5001
```

Leave the server running and open [the game on port 5001](http://127.0.0.1:5001/). Choose a difficulty and select **New Game**. Click a letter and try another with the keyboard. Watch the pattern, remaining guesses, and drawing update. Select **New Game** for another round. Press Ctrl+C in the server terminal to stop Flask.

## Project layout

| Path | Purpose |
| --- | --- |
| `game.py` | Python game rules, word selection, and player-visible state |
| `words/{easy,medium,hard}.txt` | Three server-side lists of 50 words each |
| `server.py` | Flask application factory, HTTP routes, and in-memory games |
| `static/` | HTML page, stylesheet, and JavaScript client that calls the REST API |
| `tests/test_game.py`, `tests/test_api.py` | Engine and API tests using pytest |
| `tests/browser.test.mjs` | Browser tests using Node.js, Playwright, and Chrome |
| `requirements.txt` | Python dependencies for Flask, Gunicorn, and pytest |
| `package.json`, `package-lock.json` | Browser test command and locked JavaScript dependencies |
| `Specification.md`, `TODO.md` | Assignment specification and approved browser-game plan |

## REST API

With Flask running, use a second terminal. Run the requests below in order in the same shell. The examples illustrate one Easy game whose secret word happens to be `tree`. Your ID and word will vary.

### Create a game · POST /api/games

Send exactly one field, `difficulty`, with `easy`, `medium`, or `hard` (case-insensitive). The server chooses the word and returns HTTP 201. Save the returned ID for subsequent requests.

```sh
base=http://127.0.0.1:5001/api/games
created=$(curl -fsS -H 'Content-Type: application/json' -d '{"difficulty":"easy"}' "$base")
echo "$created"
game_id=$(echo "$created" | python3 -c 'import json, sys; print(json.load(sys.stdin)["game_id"])')
```

```json
{"game_id":"abc123","difficulty":"easy","pattern":"_ _ _ _","guessed_letters":[],"incorrect_letters":[],"remaining_guesses":6,"status":"playing"}
```

### Guess a letter · POST /api/games/{game_id}/guess

Send exactly one field, `letter`, containing one ASCII letter. Uppercase and lowercase count as the same guess. An accepted guess returns HTTP 200 and the updated state.

```sh
curl -sS -H 'Content-Type: application/json' -d '{"letter":"E"}' "$base/$game_id/guess"
```

```json
{"game_id":"abc123","difficulty":"easy","pattern":"_ _ e e","guessed_letters":["e"],"incorrect_letters":[],"remaining_guesses":6,"status":"playing"}
```

### Read a game · GET /api/games/{game_id}

```sh
curl -sS "$base/$game_id"
```

HTTP 200 returns the latest state. Immediately after the example guess, the response is:

```json
{"game_id":"abc123","difficulty":"easy","pattern":"_ _ e e","guessed_letters":["e"],"incorrect_letters":[],"remaining_guesses":6,"status":"playing"}
```

The `word` field appears only when `status` becomes `won` or `lost`. A loss preserves the final guessed pattern. Both letter arrays use guess order.

### Errors

Errors have a JSON `error` message. A rejected guess leaves the game state intact. Repeat the example guess to see HTTP 409 and its message:

```sh
curl -i -H 'Content-Type: application/json' -d '{"letter":"e"}' "$base/$game_id/guess"
```

| HTTP status | Example request | Example response body |
| --- | --- | --- |
| 400 | Create with `{"difficulty":"expert"}` | `{"error":"Choose Easy, Medium, or Hard."}` |
| 400 | Guess with `{"letter":"ab"}` | `{"error":"Guess one ASCII letter."}` |
| 404 | Read or guess an unknown game ID | `{"error":"Unknown game ID."}` |
| 409 | Guess the same letter again | `{"error":"That letter has already been guessed."}` |
| 409 | Guess after a win or loss | `{"error":"This game has ended."}` |

Malformed JSON, missing fields, and extra fields return 400. A POST with a non-JSON content type returns 415.

## Run all tests

From the cloned project directory, activate the virtual environment. For the browser suite, also install Node.js 20 or newer with npm and Google Chrome (stable). Playwright uses the installed Chrome browser and starts a temporary Flask server on an available local port.

```sh
source .venv/bin/activate
python -m pytest -q
npm ci
npm test
```

The Python suite checks word selection, game rules, and the API. The browser suite plays through a win and loss with a fixed test word, checks mouse, keyboard, and emulated phone input, and exercises request failures and recovery.

## Render web service settings

On the free tier, Render puts the service to sleep after 15 minutes without traffic. The first visit afterward can take about a minute to wake it. Games are stored in process memory, so after the service wakes, select **New Game** to start again. [Render free-tier details](https://render.com/docs/free#spinning-down-on-idle)

| Setting | Value |
| --- | --- |
| Service type and language | Web Service, Python 3 |
| Repository and branch | `Ganga0506/Hangman-Game`, `main` |
| Root directory | Leave blank to use the repository root |
| Python version | `3.13.1` from the root `.python-version` file |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn --bind 0.0.0.0:$PORT --workers 1 server:app` |
| Instances | 1 |

Use Render’s assigned `PORT`. Keep one instance and one worker so all requests reach the process holding the games. The Flask app also serves the browser files directly. See [Render’s Flask guide](https://render.com/docs/deploy-flask) and [Python version settings](https://render.com/docs/python-version).

## Known limitations

- Games live in one server process. Restarting Flask clears active and finished games. Multiple independent workers would each have a different collection of games.
- Refreshing or closing the browser page loses its reference to the current game. A saved game ID remains readable through the API until the server restarts.
- Word lists and guesses use English letters A–Z. Each game allows six incorrect guesses on every difficulty.
