# Задание 5. API заметок: GET /api/notes, данные обрабатываются перед отправкой.
import json
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import database

PORT = 8000


def format_date(value):
    if isinstance(value, (date, datetime)):
        return value.strftime("%d.%m.%Y")
    return datetime.fromisoformat(str(value)).strftime("%d.%m.%Y")


class NotesHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/api/notes", "/notes"):
            self.send_json(404, {"error": "Не найдено"})
            return
        query = parse_qs(parsed.query)
        limit = None
        if "limit" in query:
            try:
                limit = int(query["limit"][0])
                if limit < 0:
                    raise ValueError
            except ValueError:
                self.send_json(400, {"error": "Неверный параметр limit"})
                return
        try:
            if query.get("simulate_error", ["0"])[0] == "1":
                raise ConnectionError("Ошибка подключения к базе данных")
            notes = database.get_notes_with_login()
        except Exception:
            self.send_json(500, {"error": "Ошибка подключения к базе данных"})
            return
        result = [
            {
                "id": note["id"],
                "title_user": note["title"] + " - " + note["login"],
                "content": note["content"],
                "formatted_date": format_date(note["created_at"]),
            }
            for note in notes
        ]
        if limit is not None:
            result = result[:limit]
        self.send_json(200, result)


if __name__ == "__main__":
    print("API запущен: http://127.0.0.1:8000/api/notes")
    HTTPServer(("127.0.0.1", PORT), NotesHandler).serve_forever()
