# Web Hangman implementation plan

This plan covers the browser game described in [Specification.md](Specification.md), within the scope of the class assignment. Each phase includes a way to verify its result.

## Phase 1 — Word lists and Python engine

- [x] Create and populate `words/easy.txt`, `words/medium.txt`, and `words/hard.txt` with one word per line. Load each list and select a random word from the requested difficulty.
- [x] Build the engine in plain Python so it runs independently of Flask and the browser. Track the secret word, masked pattern, guessed letters, incorrect letters, remaining guesses, and game status.
- [x] Reveal every occurrence of a correct letter. Win when all positions are revealed. Lose on the sixth distinct incorrect guess. Provide a public state representation for the API.
- [x] Unit-test word loading and selection for all three difficulties. With known test words, check repeated letters, invalid and duplicate input, wins, losses, terminal guesses, and answer disclosure.

## Phase 2 — Flask REST API

- [x] Implement `POST /api/games` to validate difficulty, select the word on the server, assign a unique ID, and return the initial state.
- [x] Implement `GET /api/games/{game_id}` to read state and `POST /api/games/{game_id}/guess` to submit a letter to the engine. Return JSON for successes and errors.
- [x] Use Flask's test client to play through a win and a loss. Verify status codes, field names, unchanged state after rejected requests, unknown IDs, isolation between games, and absence of the answer from active-game responses.

## Phase 3 — Browser client and behavior tests

- [x] Serve an HTML/CSS/JavaScript page with Easy, Medium, and Hard selection, a New Game button, and clickable letter buttons. Route clicks and physical keyboard guesses through the same handler.
- [x] Use `fetch()` for game requests. Render the server's pattern, guess history, and remaining guesses. Draw one figure part per miss, up to six.
- [x] Disable used letters, show request errors, and disable guessing when play ends. Show the outcome and answer. Reset the display when a new game starts.
- [x] Run browser tests against Flask with predictable test words. Exercise click and keyboard input, repeated input, drawing updates, both outcomes, and restarting at a different difficulty.

## Phase 4 — Local setup and README

- [ ] List dependencies and write README instructions for creating a virtual environment, installing packages, starting Flask, opening the game, and running the tests.
- [ ] Follow the README from a clean checkout, play a local game, and run the engine, API, and browser tests.

## Phase 5 — Render deployment

- [ ] Deploy the Flask app and browser assets together as a Render web service. Configure dependency installation and a production server that listens on the assigned port.
- [ ] Open the public HTTPS URL, play a game, and verify all three API routes on the deployed service. Add the verified URL to the README.

## Approved decisions

- **Word lists and difficulty.** Use familiar, short words for Easy, moderately challenging words for Medium, and less common or longer words for Hard. Trim lines, lowercase entries, skip blanks, and remove duplicates within each list. Report missing files, empty lists, or entries outside ASCII a–z at startup.
- **Request inputs.** Require a JSON object with just `difficulty` on creation or just `letter` on a guess. Accept difficulty names and single ASCII letters case-insensitively. The browser initially selects Easy. Missing difficulty, invalid values, extra fields, or malformed JSON receive HTTP 400. Use 415 for non-JSON content.
- **Duplicate and finished-game guesses.** During play, reject a repeated letter with HTTP 409 and leave history and remaining guesses unchanged. A guess after a win or loss also receives 409. Unknown game IDs receive 404. Return JSON errors with an `error` message.
- **Public state and answer reveal.** Return the same fields from all three successful routes: `game_id`, `difficulty`, `pattern`, `guessed_letters`, `incorrect_letters`, `remaining_guesses`, and `status`. Use 201 for creation and 200 for reads and accepted guesses. Keep letters in guess order and separate adjacent pattern positions with one space, as in `_ e _ _ e`. Omit `word` while `playing`. Include `word` once `won` or `lost`. On loss, preserve the last guessed pattern so the player can compare it with the answer.
- **Game lifetime.** Keep active and finished games in memory in a single server worker. A restart clears them. Each New Game request creates a fresh ID.

## Out of scope

- Human terminal clients, bots, bot examples, strategy analysis, and bot competitions.
- Evaluation sessions, evaluation safeguards, scoring, leaderboards, and tournaments.
- Game logs and replay, persistent storage, accounts and authentication, and multiplayer modes.
