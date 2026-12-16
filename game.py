"""Word selection and game rules for browser Hangman."""

import random
from pathlib import Path

DIFFICULTIES = ("easy", "medium", "hard")
WORD_DIR = Path(__file__).resolve().parent / "words"
MAX_MISSES = 6


class GuessConflict(ValueError):
    """A previously guessed letter or an attempt to change a finished game."""


def normalize_difficulty(value):
    if not isinstance(value, str) or value.lower() not in DIFFICULTIES:
        raise ValueError("Choose Easy, Medium, or Hard.")
    return value.lower()


def is_ascii_word(value):
    return isinstance(value, str) and value.isascii() and value.isalpha()


class WordManager:
    def __init__(self, directory=WORD_DIR):
        self._words = {}
        for difficulty in DIFFICULTIES:
            path = Path(directory) / f"{difficulty}.txt"
            words = []
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                word = line.strip()
                if not word:
                    continue
                if not is_ascii_word(word):
                    raise ValueError(f"{path}:{number}: expected ASCII letters.")
                words.append(word.lower())
            if not words:
                raise ValueError(f"{path}: word list is empty.")
            self._words[difficulty] = tuple(dict.fromkeys(words))

    def new_game(self, difficulty):
        difficulty = normalize_difficulty(difficulty)
        return HangmanGame(random.choice(self._words[difficulty]), difficulty)


class HangmanGame:
    def __init__(self, word, difficulty):
        if not is_ascii_word(word):
            raise ValueError("A secret word must contain only ASCII letters.")
        self._word = word.lower()
        self.difficulty = normalize_difficulty(difficulty)
        self._guesses = []
        self._incorrect = []
        self._status = "playing"

    def guess(self, letter):
        if self._status != "playing":
            raise GuessConflict("This game has ended.")
        if not is_ascii_word(letter) or len(letter) != 1:
            raise ValueError("Guess one ASCII letter.")
        letter = letter.lower()
        if letter in self._guesses:
            raise GuessConflict("That letter has already been guessed.")

        self._guesses.append(letter)
        if letter not in self._word:
            self._incorrect.append(letter)
            if len(self._incorrect) == MAX_MISSES:
                self._status = "lost"
        elif all(character in self._guesses for character in self._word):
            self._status = "won"
        return self.state()

    def state(self):
        """Return a snapshot safe to share with a player."""
        state = {
            "difficulty": self.difficulty,
            "pattern": " ".join(c if c in self._guesses else "_" for c in self._word),
            "guessed_letters": self._guesses.copy(),
            "incorrect_letters": self._incorrect.copy(),
            "remaining_guesses": MAX_MISSES - len(self._incorrect),
            "status": self._status,
        }
        if self._status != "playing":
            state["word"] = self._word
        return state
