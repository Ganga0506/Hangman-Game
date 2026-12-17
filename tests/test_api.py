import pytest

from server import create_app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("game.random.choice", lambda words: "tree")
    app = create_app()
    app.testing = True
    return app.test_client()


def start(client):
    response = client.post("/api/games", json={"difficulty": "Easy"})
    assert response.status_code == 201
    state = response.get_json()
    assert state == {
        "game_id": state["game_id"], "difficulty": "easy", "pattern": "_ _ _ _",
        "guessed_letters": [], "incorrect_letters": [], "remaining_guesses": 6,
        "status": "playing",
    }
    return f"/api/games/{state['game_id']}"


def assert_error(response, code):
    assert response.status_code == code
    body = response.get_json()
    assert set(body) == {"error"}
    assert isinstance(body["error"], str) and body["error"]


@pytest.mark.parametrize(("letters", "outcome", "pattern"), [
    ("Etr", "won", "t r e e"), ("exyzabc", "lost", "_ _ e e"),
])
def test_full_game(client, letters, outcome, pattern):
    path = start(client)
    initial = client.get(path)
    assert initial.status_code == 200
    assert "word" not in initial.get_json()
    for index, letter in enumerate(letters):
        response = client.post(path + "/guess", json={"letter": letter})
        assert response.status_code == 200
        state = response.get_json()
        assert state["game_id"] == path.split("/")[-1]
        assert state["guessed_letters"] == list(letters[:index + 1].lower())
        assert client.get(path).get_json() == state
        if index < len(letters) - 1:
            assert state["status"] == "playing"
            assert "word" not in state
    assert state["status"] == outcome
    assert state["pattern"] == pattern
    assert state["word"] == "tree"
    assert state["remaining_guesses"] == (6 if outcome == "won" else 0)
    assert_error(client.post(path + "/guess", json={"letter": "h"}), 409)
    assert client.get(path).get_json() == state


def test_games_independent_and_duplicates_rejected(client):
    first = start(client)
    second = start(client)
    assert first != second
    before = client.get(second).get_json()
    accepted = client.post(first + "/guess", json={"letter": "X"}).get_json()
    assert accepted["incorrect_letters"] == ["x"]
    assert accepted["remaining_guesses"] == 5
    assert_error(client.post(first + "/guess", json={"letter": "x"}), 409)
    assert client.get(first).get_json() == accepted
    assert client.get(second).get_json() == before


@pytest.mark.parametrize("body", [
    {}, [], {"difficulty": "expert"}, {"difficulty": None},
    {"difficulty": "easy", "word": "tree"},
])
def test_invalid_creation(client, body):
    assert_error(client.post("/api/games", json=body), 400)


@pytest.mark.parametrize("body", [
    {}, [], {"letter": "ab"}, {"letter": "é"}, {"letter": 1},
    {"letter": "x", "word": "tree"},
])
def test_invalid_guess(client, body):
    path = start(client)
    before = client.get(path).get_json()
    assert_error(client.post(path + "/guess", json=body), 400)
    assert client.get(path).get_json() == before


@pytest.mark.parametrize(("body", "media_type", "status"), [
    ("{", "application/json", 400), ("null", "application/json", 400),
    ("plain text", "text/plain", 415),
])
def test_invalid_request_format(client, body, media_type, status):
    path = start(client)
    before = client.get(path).get_json()
    for endpoint in ("/api/games", path + "/guess"):
        assert_error(client.post(endpoint, data=body, content_type=media_type), status)
    assert client.get(path).get_json() == before


def test_unknown_game(client):
    assert_error(client.get("/api/games/unknown"), 404)
    assert_error(client.post("/api/games/unknown/guess", json={"letter": "e"}), 404)
