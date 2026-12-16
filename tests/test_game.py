import pytest

from game import DIFFICULTIES, WORD_DIR, GuessConflict, HangmanGame, WordManager


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_bundled_word_selection(difficulty):
    game = WordManager().new_game(difficulty.upper())
    assert game.state()["difficulty"] == difficulty
    assert "word" not in game.state()
    for letter in "abcdefghijklmnopqrstuvwxyz":
        state = game.guess(letter)
        if state["status"] != "playing":
            break
    assert state["word"] in (WORD_DIR / f"{difficulty}.txt").read_text().splitlines()


def test_lists_normalized_before_random_selection(tmp_path, monkeypatch):
    for difficulty in DIFFICULTIES:
        (tmp_path / f"{difficulty}.txt").write_text(" Cat  \n\nDOG\ncat\n")

    def choose(options):
        assert tuple(options) == ("cat", "dog")
        return "dog"

    monkeypatch.setattr("game.random.choice", choose)
    assert WordManager(tmp_path).new_game("easy").guess("d")["pattern"] == "d _ _"


@pytest.mark.parametrize("contents", [None, "\n ", "apple\npear2", "Kelp"])
def test_invalid_word_list_at_startup(tmp_path, contents):
    if contents is not None:
        (tmp_path / "easy.txt").write_text(contents)
    error = FileNotFoundError if contents is None else ValueError
    with pytest.raises(error, match=r"easy\.txt"):
        WordManager(tmp_path)


@pytest.mark.parametrize("difficulty", ["", "expert", None])
def test_invalid_difficulty(difficulty):
    with pytest.raises(ValueError):
        WordManager().new_game(difficulty)


def test_reveal_all_occurrences_and_win():
    game = HangmanGame("Verge", "Medium")
    assert game.state() == {
        "difficulty": "medium", "pattern": "_ _ _ _ _", "guessed_letters": [],
        "incorrect_letters": [], "remaining_guesses": 6, "status": "playing",
    }
    state = game.guess("E")
    assert state["pattern"] == "_ e _ _ e"
    assert "word" not in state
    for letter in "vrg":
        state = game.guess(letter)
    assert state["word"] == "verge"
    assert state["status"] == "won"
    assert state["pattern"] == "v e r g e"
    assert state["guessed_letters"] == list("evrg")
    assert state["remaining_guesses"] == 6
    with pytest.raises(GuessConflict):
        game.guess("x")
    assert game.state() == state


def test_loss_on_sixth_distinct_miss():
    game = HangmanGame("cat", "easy")
    game.guess("a")
    for misses, letter in enumerate("bdefgh", 1):
        state = game.guess(letter)
        assert state["remaining_guesses"] == 6 - misses
        if misses < 6:
            assert state["status"] == "playing"
            assert "word" not in state
    assert state["status"] == "lost"
    assert state["word"] == "cat"
    assert state["pattern"] == "_ a _"
    assert state["incorrect_letters"] == list("bdefgh")
    with pytest.raises(GuessConflict):
        game.guess("t")
    assert game.state() == state


@pytest.mark.parametrize("letter", ["a", "x"])
def test_duplicate_does_not_change_state(letter):
    game = HangmanGame("cat", "easy")
    before = game.guess(letter)
    with pytest.raises(GuessConflict):
        game.guess(letter.upper())
    assert game.state() == before


@pytest.mark.parametrize("letter", ["", "ab", " a", "1", "-", "é", "K", None, 1])
def test_invalid_guess_does_not_change_state(letter):
    game = HangmanGame("cat", "easy")
    before = game.state()
    with pytest.raises(ValueError):
        game.guess(letter)
    assert game.state() == before


def test_snapshot_cannot_modify_game_history():
    game = HangmanGame("cat", "easy")
    snapshot = game.guess("x")
    snapshot["guessed_letters"].clear()
    snapshot["incorrect_letters"].clear()
    assert game.state()["guessed_letters"] == ["x"]
    assert game.state()["incorrect_letters"] == ["x"]
