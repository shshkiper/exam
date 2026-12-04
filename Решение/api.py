import json
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import database

# Порт, на котором крутится сервер
PORT = 8000


# Дата из базы приходит как 2027-03-15, а в ответе нужна как 15.03.2027
def format_date(value):
    if isinstance(value, (date, datetime)):
        return value.strftime("%d.%m.%Y")
    return datetime.fromisoformat(str(value)).strftime("%d.%m.%Y")


# Обработчик запросов к API
class NotesHandler(BaseHTTPRequestHandler):
    # Отключил стандартные логи в консоль, чтобы не мусорили
    def log_message(self, format, *args):
        return

    # Собираю ответ и отправляю его сразу в JSON
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # Единственный эндпоинт GET /api/notes (и /notes на всякий случай)
    def do_GET(self):
        parsed = urlparse(self.path)
        # Если путь не наш отдаю 404
        if parsed.path not in ("/api/notes", "/notes"):
            self.send_json(404, {"error": "Не найдено"})
            return
        query = parse_qs(parsed.query)
        limit = None
        # limit необязательный если прислали не число или минус - то уже 400
        if "limit" in query:
            try:
                limit = int(query["limit"][0])
                if limit < 0:
                    raise ValueError
            except ValueError:
                self.send_json(400, {"error": "Неверный параметр limit"})
                return
        try:
            # simulate_error=1 нужен для теста на 500, как в коллекции Postman
            if query.get("simulate_error", ["0"])[0] == "1":
                raise ConnectionError("Ошибка подключения к базе данных")
            notes = database.get_notes_with_login()
        except Exception:
            # База упала отдаю 500 с текстом ошибки
            self.send_json(500, {"error": "Ошибка подключения к базе данных"})
            return
        # Перед отправкой обрабатываю данные как требует задание
        # склеиваю заголовок и логин через " - ", дату перевожу в ДД.ММ.ГГГГ
        result = [
            {
                "id": note["id"],
                "title_user": note["title"] + " - " + note["login"],
                "content": note["content"],
                "formatted_date": format_date(note["created_at"]),
            }
            for note in notes
        ]
        # limit применяю уже к готовому списку
        if limit is not None:
            result = result[:limit]
        self.send_json(200, result)


# Точка входа 
if __name__ == "__main__":
    print("API запущен: http://127.0.0.1:8000/api/notes")
    HTTPServer(("127.0.0.1", PORT), NotesHandler).serve_forever()
