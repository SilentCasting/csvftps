"""Interface languages of the desktop app.

Texts are looked up by their English wording, so a missing translation shows
up in English instead of breaking the window. The log stays in English.
"""

from __future__ import annotations

import os
import sys

LANGUAGES = {"en": "English", "uk": "Українська"}

_current = "en"

UK = {
    "Converts a CSV or Excel file with your rules and uploads it to an FTPS server on schedule.": (
        "Перетворює CSV або Excel за вашими правилами й вивантажує на FTPS-сервер за розкладом."
    ),
    "System": "Системна",
    "Light": "Світла",
    "Dark": "Темна",
    # Files
    "Files": "Файли",
    "Input file": "Вхідний файл",
    "Converted file": "Перетворений файл",
    "Browse…": "Огляд…",
    "CSV or Excel (.xlsx). Written on every run, then uploaded with the files below.": (
        "CSV або Excel (.xlsx). Записується щоразу й вивантажується разом із файлами нижче."
    ),
    "Also upload": "Також вивантажити",
    "Add files…": "Додати файли…",
    "One file per line. They are uploaded as they are, without conversion.": (
        "Один файл у рядку. Вони вивантажуються як є, без перетворення."
    ),
    "Run as soon as a file changes": "Запускати одразу після зміни файлу",
    "Upload only changed files": "Вивантажувати тільки змінені файли",
    # Conversion
    "Conversion": "Перетворення",
    "CSV delimiter": "Роздільник CSV",
    "CSV input encoding": "Кодування входу CSV",
    "CSV output encoding": "Кодування виходу CSV",
    "Excel sheet": "Аркуш Excel",
    "first sheet": "перший аркуш",
    "Column to convert": "Колонка",
    "Number from 0, or the column name": "Номер з 0 або назва колонки",
    "Header marker column": "Колонка маркера",
    "Header markers": "Маркери заголовків",
    "Comma-separated. The first row is\nalways a header.": "Через кому. Перший рядок\nзавжди заголовок.",
    "Treat as empty": "Вважати порожнім",
    "Empty becomes": "Замість порожнього",
    "Ranges": "Діапазони",
    "  from ≤ value < to · first match wins": "  від ≤ значення < до · перший збіг",
    "Reset": "Скинути",
    "Add range": "Додати",
    "Preview": "Перегляд",
    "From": "Від",
    "To": "До",
    "Becomes": "Стає",
    "label": "назва",
    # Server
    "Server": "Сервер",
    "Host": "Хост",
    "Port": "Порт",
    "User": "Користувач",
    "Password": "Пароль",
    "Remember password": "Запам'ятати пароль",
    "Remote folder": "Папка на сервері",
    "Leave empty for the folder you land in after login.": (
        "Залиште порожнім, щоб узяти папку, яка відкривається після входу."
    ),
    "Verify the server certificate": "Перевіряти сертифікат сервера",
    "Turn off only for a server with a self-signed certificate you trust.": (
        "Вимикайте тільки для сервера із самопідписаним сертифікатом, якому довіряєте."
    ),
    "Test connection": "Перевірити з'єднання",
    "The password is kept in the system keyring (Windows Credential Manager).": (
        "Пароль зберігається в системному сховищі (Диспетчер облікових даних Windows)."
    ),
    # Log and footer
    "Log": "Журнал",
    "Clear": "Очистити",
    "History": "Історія",
    "Open settings folder": "Папка налаштувань",
    "Start": "Старт",
    "Stop": "Стоп",
    "Stopping…": "Зупинка…",
    "Run once": "Один запуск",
    "Convert only": "Лише перетворити",
    "Every": "Кожні",
    "min": "хв",
    # Status
    "Idle": "Очікування",
    "Stopped": "Зупинено",
    "Converting…": "Перетворення…",
    "Uploading…": "Вивантаження…",
    "Connecting…": "З'єднання…",
    "Running…": "Працює…",
    "Reading…": "Читання…",
    "Stopping after the current step…": "Зупиниться після поточного кроку…",
    "Failed: {error}": "Помилка: {error}",
    "Done at {time}": "Готово о {time}",
    "Last run {time} failed": "Запуск о {time} не вдався",
    "Last run {time}: some files missing": "Запуск о {time}: бракує файлів",
    "Last run {time} OK": "Запуск о {time} успішний",
    "{last} · next run at {time}": "{last} · наступний о {time}",
    # Preview and history windows
    "Row": "Рядок",
    "Before": "Було",
    "After": "Стане",
    "Data": "Дані",
    "(kept)": "(без змін)",
    "{shown} of {total} rows. Nothing has been written.": "{shown} з {total} рядків. Нічого не записано.",
    "kept as is: {count}": "без змін: {count}",
    "Time": "Час",
    "Status": "Стан",
    "Converted": "Перетворено",
    "Uploaded": "Вивантажено",
    "Unchanged": "Без змін",
    "Seconds": "Секунд",
    "Error": "Помилка",
    "ok": "успішно",
    "partial": "частково",
    "failed": "помилка",
    "No runs yet.": "Запусків ще не було.",
    "Last runs: {count}": "Останні запуски: {count}",
    # Dialogs
    "Check the settings": "Перевірте налаштування",
    "Could not save the settings": "Не вдалося зберегти налаштування",
    "Reset ranges?": "Скинути діапазони?",
    "Replace the ranges with the default size groups?": "Замінити діапазони стандартними групами розмірів?",
    "Password needed": "Потрібен пароль",
    "Enter the FTPS password on the Server tab.": "Введіть пароль FTPS на вкладці «Сервер».",
    "Stop and quit?": "Зупинити й вийти?",
    "The schedule is running. Stop it and close the app?": (
        "Розклад працює. Зупинити його й закрити застосунок?"
    ),
    "Choose the input file": "Оберіть вхідний файл",
    "Save the converted file as": "Зберегти перетворений файл як",
    "Files to upload as they are": "Файли для вивантаження без змін",
    "CSV or Excel": "CSV або Excel",
    "CSV files": "Файли CSV",
    "CSV file": "Файл CSV",
    "Excel workbooks": "Книги Excel",
    "Excel workbook": "Книга Excel",
    "All files": "Усі файли",
    # Form problems
    "choose the input file and where to save the converted file (Files tab)": (
        "оберіть вхідний файл і куди зберегти перетворений (вкладка «Файли»)"
    ),
    "header marker column": "колонка маркера",
    "port": "порт",
    "interval": "інтервал",
    "interval: enter the minutes between runs": "інтервал: введіть кількість хвилин між запусками",
    "range {number}, from": "діапазон {number}, від",
    "range {number}, to": "діапазон {number}, до",
    "{name}: enter a whole number": "{name}: введіть ціле число",
    "{name}: enter a number": "{name}: введіть число",
}


def set_language(code: str) -> str:
    """Switch to ``code``, or to the system language if it is empty. Returns the code used."""
    global _current
    _current = code if code in LANGUAGES else system_language()
    return _current


def system_language() -> str:
    if sys.platform == "win32":
        import ctypes

        # The low 10 bits are the primary language; 0x22 is Ukrainian.
        return "uk" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x22 else "en"
    locale = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    return "uk" if locale.startswith("uk") else "en"


def tr(text: str, **values: object) -> str:
    """Translate ``text`` and fill in its ``{placeholders}``."""
    translated = UK.get(text, text) if _current == "uk" else text
    return translated.format(**values) if values else translated
