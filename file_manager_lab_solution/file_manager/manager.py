from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


class FileManager:
    def __init__(self, user_root: Path, quota_bytes: int):
        self.user_root = user_root.resolve()
        self.current_dir = self.user_root
        self.quota_bytes = int(quota_bytes)
        self.user_root.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, raw_path: str | None = None) -> Path:
        raw_path = (raw_path or ".").strip()
        candidate = Path(raw_path)
        if candidate.is_absolute():
            resolved = candidate.resolve()
        else:
            resolved = (self.current_dir / candidate).resolve()
        if self.user_root != resolved and self.user_root not in resolved.parents:
            raise ValueError("Выход за пределы рабочей директории запрещен")
        return resolved

    def _relative(self, path: Path) -> str:
        if path == self.user_root:
            return "/"
        return "/" + path.relative_to(self.user_root).as_posix()

    def _path_size(self, path: Path) -> int:
        if not path.exists():
            return 0
        if path.is_file():
            return path.stat().st_size
        total = 0
        for item in path.rglob("*"):
            if item.is_file():
                total += item.stat().st_size
        return total

    def _used_space(self) -> int:
        return self._path_size(self.user_root)

    def _ensure_quota(self, extra_bytes: int) -> None:
        if self._used_space() + extra_bytes > self.quota_bytes:
            raise ValueError("Превышена квота дискового пространства")

    def pwd(self) -> str:
        return self._relative(self.current_dir)

    def ls(self, raw_path: str | None = None) -> str:
        target = self._resolve_path(raw_path)
        if not target.exists():
            raise ValueError("Путь не найден")
        if target.is_file():
            return target.name
        items = sorted(target.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
        if not items:
            return "Пусто"
        rows = []
        for item in items:
            label = "DIR" if item.is_dir() else "FILE"
            rows.append(f"{label:<4} {item.name}")
        return "\n".join(rows)

    def cd(self, raw_path: str) -> str:
        target = self._resolve_path(raw_path)
        if not target.exists() or not target.is_dir():
            raise ValueError("Директория не найдена")
        self.current_dir = target
        return self.pwd()

    def mkdir(self, raw_path: str) -> str:
        target = self._resolve_path(raw_path)
        target.mkdir(parents=True, exist_ok=False)
        return f"Создано: {self._relative(target)}"

    def rmdir(self, raw_path: str) -> str:
        target = self._resolve_path(raw_path)
        if not target.exists() or not target.is_dir():
            raise ValueError("Директория не найдена")
        shutil.rmtree(target)
        if self.current_dir == target or target in self.current_dir.parents:
            self.current_dir = self.user_root
        return f"Удалено: {self._relative(target)}"

    def touch(self, raw_path: str) -> str:
        target = self._resolve_path(raw_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.touch()
        return f"Создан файл: {self._relative(target)}"

    def read(self, raw_path: str) -> str:
        target = self._resolve_path(raw_path)
        if not target.exists() or not target.is_file():
            raise ValueError("Файл не найден")
        return target.read_text(encoding="utf-8")

    def write(self, raw_path: str, text: str, append: bool = False) -> str:
        target = self._resolve_path(raw_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        previous_size = target.stat().st_size if target.exists() else 0
        incoming_size = len(text.encode("utf-8"))
        extra_bytes = incoming_size if append else max(0, incoming_size - previous_size)
        self._ensure_quota(extra_bytes)
        mode = "a" if append else "w"
        with target.open(mode, encoding="utf-8") as output_file:
            output_file.write(text)
        return f"Записано: {self._relative(target)}"

    def delete(self, raw_path: str) -> str:
        target = self._resolve_path(raw_path)
        if not target.exists():
            raise ValueError("Путь не найден")
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        if self.current_dir == target or target in self.current_dir.parents:
            self.current_dir = self.user_root
        return f"Удалено: {self._relative(target)}"

    def copy(self, source_path: str, destination_path: str) -> str:
        source = self._resolve_path(source_path)
        destination = self._resolve_path(destination_path)
        if not source.exists():
            raise ValueError("Источник не найден")
        self._ensure_quota(self._path_size(source))
        if source.is_dir():
            shutil.copytree(source, destination)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        return f"Скопировано: {self._relative(source)} -> {self._relative(destination)}"

    def move(self, source_path: str, destination_path: str) -> str:
        source = self._resolve_path(source_path)
        destination = self._resolve_path(destination_path)
        if not source.exists():
            raise ValueError("Источник не найден")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
        if self.current_dir == source or source in self.current_dir.parents:
            self.current_dir = self.user_root
        return f"Перемещено: {self._relative(destination)}"

    def rename(self, source_path: str, new_name: str) -> str:
        if not new_name or any(symbol in new_name for symbol in "\\/"):
            raise ValueError("Некорректное новое имя")
        source = self._resolve_path(source_path)
        if not source.exists():
            raise ValueError("Путь не найден")
        destination = source.with_name(new_name)
        source.rename(destination)
        if self.current_dir == source:
            self.current_dir = destination
        return f"Переименовано: {self._relative(destination)}"

    def archive(self, source_path: str, archive_name: str) -> str:
        source = self._resolve_path(source_path)
        archive_path = self._resolve_path(archive_name)
        if not source.exists():
            raise ValueError("Источник не найден")
        if archive_path.suffix.lower() != ".zip":
            archive_path = archive_path.with_suffix(".zip")
        self._ensure_quota(self._path_size(source))
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            if source.is_file():
                archive.write(source, arcname=source.name)
            else:
                for item in source.rglob("*"):
                    archive.write(item, arcname=item.relative_to(source.parent))
        return f"Архив создан: {self._relative(archive_path)}"

    def extract(self, archive_path: str, destination_path: str | None = None) -> str:
        archive = self._resolve_path(archive_path)
        destination = self._resolve_path(destination_path or ".")
        if not archive.exists() or archive.suffix.lower() != ".zip":
            raise ValueError("Архив не найден")
        with zipfile.ZipFile(archive, "r") as zip_file:
            extra_bytes = sum(item.file_size for item in zip_file.infolist())
            self._ensure_quota(extra_bytes)
            destination.mkdir(parents=True, exist_ok=True)
            zip_file.extractall(destination)
        return f"Архив распакован: {self._relative(destination)}"

    def quota(self) -> str:
        return f"Использовано: {self._used_space()} из {self.quota_bytes} байт"
