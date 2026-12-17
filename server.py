"""Flask API for a single-worker, in-memory Hangman service."""

from threading import Lock
from uuid import uuid4

from flask import Flask, abort, request
from werkzeug.exceptions import HTTPException

from game import GuessConflict, WordManager


def request_field(name):
    body = request.get_json()
    if not isinstance(body, dict) or set(body) != {name}:
        abort(400, description=f"Send a JSON object containing only '{name}'.")
    return body[name]


def create_app():
    app = Flask(__name__)
    words = WordManager()
    games = {}
    lock = Lock()

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.errorhandler(HTTPException)
    def json_error(error):
        response = error.get_response()
        response.set_data(app.json.dumps({"error": error.description}))
        response.content_type = "application/json"
        return response

    def find_game(game_id):
        if game_id not in games:
            abort(404, description="Unknown game ID.")
        return games[game_id]

    @app.post("/api/games")
    def create_game():
        difficulty = request_field("difficulty")
        try:
            game = words.new_game(difficulty)
        except ValueError as error:
            abort(400, description=str(error))
        game_id = uuid4().hex
        with lock:
            games[game_id] = game
            return {"game_id": game_id, **game.state()}, 201

    @app.get("/api/games/<game_id>")
    def read_game(game_id):
        with lock:
            return {"game_id": game_id, **find_game(game_id).state()}

    @app.post("/api/games/<game_id>/guess")
    def guess(game_id):
        with lock:
            game = find_game(game_id)
        letter = request_field("letter")
        with lock:
            try:
                state = game.guess(letter)
            except GuessConflict as error:
                abort(409, description=str(error))
            except ValueError as error:
                abort(400, description=str(error))
        return {"game_id": game_id, **state}

    return app


app = create_app()
