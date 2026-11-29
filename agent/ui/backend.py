"""Accès aux données de la bibliothèque par le binaire C++.

L'interface ne lit pas les fichiers `.txt` : elle interroge le projet C++ en
mode machine (`--list`, `--add-book`, `--add-user`, `--remove-book`,
`--checkout`, `--return`, `--backup`) et récupère du JSON. Les règles métier et
le format de stockage restent donc côté C++.
"""

from __future__ import annotations

import json
import subprocess
import unicodedata
from dataclasses import dataclass
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = AGENT_DIR / "data"
DEFAULT_BINARY = AGENT_DIR / "build" / "bibliotheque"

TIMEOUT_SECONDS = 15


class BackendError(RuntimeError):
    """Erreur lisible directement dans la barre de statut."""


@dataclass(frozen=True)
class Book:
    title: str
    author: str
    isbn: str
    available: bool
    borrower_id: str


@dataclass(frozen=True)
class User:
    name: str
    user_id: str
    borrowed_isbns: tuple[str, ...]


@dataclass(frozen=True)
class Stats:
    books: int = 0
    available: int = 0
    borrowed: int = 0
    users: int = 0


def normalize(value: str) -> str:
    """Minuscules sans accents, pour une recherche tolérante."""
    decomposed = unicodedata.normalize("NFD", str(value))
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").lower()


class LibraryBackend:
    """Client du binaire `bibliotheque` et cache de son dernier état."""

    def __init__(
        self,
        data_dir: Path | str = DEFAULT_DATA_DIR,
        binary: Path | str = DEFAULT_BINARY,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.binary = Path(binary)
        self.books: list[Book] = []
        self.users: list[User] = []
        self.stats = Stats()
        self._books_by_isbn: dict[str, Book] = {}
        self._users_by_id: dict[str, User] = {}

    # --- Commandes ---------------------------------------------------------

    def refresh(self) -> None:
        """Recharge tout l'état depuis le binaire."""
        self._apply(self._run("--list"))

    def add_book(self, title: str, author: str, isbn: str) -> None:
        """Ajoute un livre disponible et récupère l'état à jour."""
        self._apply(self._run("--add-book", title, author, isbn))

    def add_user(self, name: str, user_id: str) -> None:
        """Ajoute un utilisateur sans emprunt et récupère l'état à jour."""
        self._apply(self._run("--add-user", name, user_id))

    def remove_book(self, isbn: str) -> None:
        """Supprime un livre disponible et récupère l'état à jour."""
        self._apply(self._run("--remove-book", isbn))

    def checkout(self, isbn: str, user_id: str) -> None:
        self._apply(self._run("--checkout", isbn, user_id))

    def return_book(self, isbn: str) -> None:
        self._apply(self._run("--return", isbn))

    def backup(self) -> list[str]:
        """Crée/écrase `books.txt.backup` et `users.txt.backup`.

        Renvoie les noms des copies réalisées (sans leur répertoire).
        """
        payload = self._run("--backup")
        self._apply(payload)
        return [Path(name).name for name in payload.get("backup", ())]

    # --- Consultation ------------------------------------------------------

    def book(self, isbn: str) -> Book | None:
        return self._books_by_isbn.get(isbn)

    def user(self, user_id: str) -> User | None:
        return self._users_by_id.get(user_id)

    def borrower_name(self, book: Book) -> str:
        if not book.borrower_id:
            return ""
        user = self._users_by_id.get(book.borrower_id)
        return user.name if user else book.borrower_id

    def loans_of(self, user: User) -> list[Book]:
        """Ouvrages réellement marqués comme empruntés par cet utilisateur."""
        return [book for book in self.books if book.borrower_id == user.user_id]

    # --- Interne -----------------------------------------------------------

    def _run(self, *arguments: str) -> dict:
        if not self.binary.exists():
            raise BackendError(
                f"binaire introuvable : {self.binary} — compilez avec "
                "« cmake -S . -B build && cmake --build build »."
            )
        if not self.data_dir.is_dir():
            raise BackendError(f"répertoire de données introuvable : {self.data_dir}.")

        command = [str(self.binary), "-d", str(self.data_dir), *arguments]
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as exc:
            raise BackendError("le binaire C++ ne répond pas.") from exc
        except OSError as exc:
            raise BackendError(f"impossible de lancer le binaire : {exc}") from exc

        # 0 = succès, 2 = opération refusée (le binaire renvoie alors du JSON).
        if completed.returncode not in (0, 2):
            detail = completed.stderr.strip().splitlines()
            raise BackendError(detail[-1] if detail else f"code de sortie {completed.returncode}.")

        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise BackendError("réponse illisible du binaire C++.") from exc

        if not payload.get("ok"):
            raise BackendError(payload.get("error") or "opération refusée par le binaire.")
        return payload

    def _apply(self, payload: dict) -> None:
        self.books = [
            Book(
                title=item.get("title", ""),
                author=item.get("author", ""),
                isbn=item.get("isbn", ""),
                available=bool(item.get("available")),
                borrower_id=item.get("borrowerId", ""),
            )
            for item in payload.get("books", ())
        ]
        self.users = [
            User(
                name=item.get("name", ""),
                user_id=item.get("userId", ""),
                borrowed_isbns=tuple(item.get("borrowedIsbns", ())),
            )
            for item in payload.get("users", ())
        ]
        stats = payload.get("stats", {})
        self.stats = Stats(
            books=int(stats.get("books", len(self.books))),
            available=int(stats.get("available", 0)),
            borrowed=int(stats.get("borrowed", 0)),
            users=int(stats.get("users", len(self.users))),
        )
        self._books_by_isbn = {book.isbn: book for book in self.books}
        self._users_by_id = {user.user_id: user for user in self.users}
