from __future__ import annotations

import getpass
import shlex

from .auth import AuthManager
from .manager import FileManager


HELP_TEXT = """help
register <имя>
login <имя>
ls [путь]
cd <путь>
pwd
mkdir <путь>
rmdir <путь>
touch <путь>
read <файл>
write <файл> <текст>
append <файл> <текст>
rm <путь>
cp <источник> <назначение>
mv <источник> <назначение>
ren <путь> <новое_имя>
zip <источник> <архив>
unzip <архив> [папка]
quota
logout
exit"""


class ConsoleUI:
    def __init__(self):
        self.auth = AuthManager()
        self.session = None
        self.manager = None

    @staticmethod
    def _frame(title: str, body: str) -> str:
        lines = body.splitlines() or [""]
        width = max(len(title), *(len(line) for line in lines))
        top = f"┌─ {title}{'─' * (width - len(title) + 1)}┐"
        middle = [f"│ {line.ljust(width)} │" for line in lines]
        bottom = f"└{'─' * (width + 2)}┘"
        return "\n".join([top, *middle, bottom])

    def _print(self, title: str, body: str) -> None:
        print(self._frame(title, body))

    def _login(self, username: str) -> None:
        password = getpass.getpass("Пароль: ")
        self.session = self.auth.login(username, password)
        self.manager = FileManager(self.session["root"], self.session["quota_bytes"])
        self._print("SESSION", f"Пользователь: {username}\nКаталог: {self.manager.pwd()}")

    def _register(self, username: str) -> None:
        password = getpass.getpass("Пароль: ")
        self.auth.register(username, password)
        self._print("REGISTER", f"Создан пользователь: {username}")

    def _require_session(self) -> FileManager:
        if self.manager is None:
            raise ValueError("Сначала выполните вход")
        return self.manager

    def run(self) -> None:
        self._print("FILE MANAGER", "Команда help выводит список команд")
        while True:
            prompt = "guest" if self.session is None else self.session["username"]
            location = "/" if self.manager is None else self.manager.pwd()
            raw_command = input(f"[{prompt} {location}] > ").strip()
            if not raw_command:
                continue
            try:
                parts = shlex.split(raw_command)
                command = parts[0].lower()
                args = parts[1:]

                if command == "help":
                    self._print("HELP", HELP_TEXT)
                elif command == "register" and len(args) == 1:
                    self._register(args[0])
                elif command == "login" and len(args) == 1:
                    self._login(args[0])
                elif command == "logout":
                    self.session = None
                    self.manager = None
                    self._print("SESSION", "Выход выполнен")
                elif command == "exit":
                    break
                else:
                    manager = self._require_session()
                    if command == "ls":
                        self._print("LS", manager.ls(args[0] if args else None))
                    elif command == "cd" and len(args) == 1:
                        self._print("CD", manager.cd(args[0]))
                    elif command == "pwd":
                        self._print("PWD", manager.pwd())
                    elif command == "mkdir" and len(args) == 1:
                        self._print("MKDIR", manager.mkdir(args[0]))
                    elif command == "rmdir" and len(args) == 1:
                        self._print("RMDIR", manager.rmdir(args[0]))
                    elif command == "touch" and len(args) == 1:
                        self._print("TOUCH", manager.touch(args[0]))
                    elif command == "read" and len(args) == 1:
                        self._print("READ", manager.read(args[0]) or "")
                    elif command == "write" and len(args) >= 2:
                        self._print("WRITE", manager.write(args[0], " ".join(args[1:])))
                    elif command == "append" and len(args) >= 2:
                        self._print("APPEND", manager.write(args[0], " ".join(args[1:]), append=True))
                    elif command == "rm" and len(args) == 1:
                        self._print("REMOVE", manager.delete(args[0]))
                    elif command == "cp" and len(args) == 2:
                        self._print("COPY", manager.copy(args[0], args[1]))
                    elif command == "mv" and len(args) == 2:
                        self._print("MOVE", manager.move(args[0], args[1]))
                    elif command == "ren" and len(args) == 2:
                        self._print("RENAME", manager.rename(args[0], args[1]))
                    elif command == "zip" and len(args) == 2:
                        self._print("ZIP", manager.archive(args[0], args[1]))
                    elif command == "unzip" and len(args) in {1, 2}:
                        target = args[1] if len(args) == 2 else None
                        self._print("UNZIP", manager.extract(args[0], target))
                    elif command == "quota":
                        self._print("QUOTA", manager.quota())
                    else:
                        raise ValueError("Некорректная команда")
            except Exception as error:
                self._print("ERROR", str(error))
