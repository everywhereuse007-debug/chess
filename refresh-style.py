"""Refresh the embedded Arshad Chess.com opening profile from public games."""
import collections
import io
import json
import time
import urllib.request
from pathlib import Path

import chess
import chess.pgn

USERNAME = "ArshadAli0007"
PAGE = Path("index.html")
BEGIN = "/*ARSHAD_STYLE_BEGIN*/"
END = "/*ARSHAD_STYLE_END*/"
START_KEY = '"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -":{'


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "ArshadAliChess/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def collect():
    archives = fetch(f"https://api.chess.com/pub/player/{USERNAME}/games/archives")["archives"]
    counts = collections.defaultdict(collections.Counter)
    total = 0
    for url in archives:
        for item in fetch(url).get("games", []):
            if item.get("rules", "chess") != "chess" or not item.get("pgn"):
                continue
            game = chess.pgn.read_game(io.StringIO(item["pgn"]))
            if not game or game.errors or game.board().fen() != chess.STARTING_FEN:
                continue
            colors = [color for color, tag in ((True, "White"), (False, "Black"))
                      if game.headers.get(tag, "").casefold() == USERNAME.casefold()]
            if len(colors) != 1:
                continue
            total += 1
            board = game.board()
            for ply, move in enumerate(game.mainline_moves()):
                if ply >= 18:
                    break
                if board.turn == colors[0]:
                    counts[" ".join(board.fen().split()[:4])][move.uci()] += 1
                board.push(move)
    if not total or not counts:
        raise RuntimeError("No standard games found; keeping the existing site.")
    print(f"Processed {total} public standard games, {len(counts)} positions")
    return counts


def object_end(text, start):
    depth = 0
    quoted = False
    escaped = False
    for i in range(start, len(text)):
        char = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise RuntimeError("Could not locate the end of the embedded profile.")


def update(counts):
    page = PAGE.read_text(encoding="utf-8")
    if BEGIN in page or END in page:
        if page.count(BEGIN) != 1 or page.count(END) != 1:
            raise RuntimeError("Invalid profile markers.")
        start = page.index(BEGIN)
        end = page.index(END, start) + len(END)
    else:
        if page.count(START_KEY) != 1:
            raise RuntimeError("Cannot identify the original embedded profile.")
        start = page.index(START_KEY) - 1
        if page[start] != "{":
            raise RuntimeError("Invalid original profile.")
        end = object_end(page, start)
    data = json.dumps(counts, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    result = page[:start] + BEGIN + data + END + page[end:]
    if result != page:
        PAGE.write_text(result, encoding="utf-8")
        print("Updated index.html")
    else:
        print("Profile unchanged")


if __name__ == "__main__":
    update(collect())
