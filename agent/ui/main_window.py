"""Fenêtre principale : livres et utilisateurs lus via le binaire C++.

Cette étape est en lecture seule : les boutons d'action sont visibles pour
montrer la mise en page, mais désactivés tant que les commandes d'écriture ne
sont pas branchées.
"""

from __future__ import annotations

import customtkinter as ctk

import theme
from backend import BackendError, Book, LibraryBackend, User, normalize
from components import (
    ActionBar,
    InfoPanel,
    ListPanel,
    PillButton,
    SearchField,
    StatusBar,
    TabBar,
)

TABS = ("Livre", "Utilisateur")
INFO_TITLES = ("Info livre", "Info utilisateur")
SEARCH_PLACEHOLDERS = ("Titre, auteur ou ISBN", "Nom ou identifiant")


class MainWindow(ctk.CTk):
    """Fenêtre principale de l'application de gestion de bibliothèque."""

    def __init__(self, backend: LibraryBackend) -> None:
        super().__init__()

        self._backend = backend
        self._tab_index = 0
        self._selected = 0
        self._items: list[Book | User] = []
        self._search_job: str | None = None

        self.title("Gestion de bibliothèque")
        theme.apply(self)
        theme.center(self)

        self._build()
        self.reload()

    # --- Construction ------------------------------------------------------

    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_body()
        self._build_footer()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=theme.SURFACE,
            corner_radius=theme.RADIUS_PANEL,
            height=theme.TOPBAR_HEIGHT,
        )
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=theme.PADDING,
            pady=(theme.PADDING, theme.GAP),
        )
        header.grid_columnconfigure(1, weight=1)
        header.grid_propagate(False)

        self._tabbar = TabBar(header, TABS, on_select=self._on_tab)
        self._tabbar.grid(row=0, column=0, sticky="w")

        self._search = SearchField(
            header,
            on_change=self._on_search,
            placeholder=SEARCH_PLACEHOLDERS[0],
        )
        self._search.grid(row=0, column=1, sticky="ew", padx=(theme.GAP, 13), pady=13)

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color=theme.BACKGROUND, corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew", padx=theme.PADDING)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=2, uniform="body")
        body.grid_columnconfigure(1, weight=1, minsize=330, uniform="body")

        self._list = ListPanel(body, on_select=self._on_row_select)
        self._list.grid(row=0, column=0, sticky="nsew", padx=(0, theme.GAP))

        side = ctk.CTkFrame(body, fg_color=theme.BACKGROUND, corner_radius=0)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_rowconfigure(0, weight=1)
        side.grid_columnconfigure(0, weight=1)

        self._info = InfoPanel(side, title=INFO_TITLES[0])
        self._info.grid(row=0, column=0, sticky="nsew", pady=(0, theme.GAP))

        self._actions = ActionBar(
            side,
            (
                ("Emprunter", lambda: None),
                ("Retourner", lambda: None),
                ("Supprimer", lambda: None),
            ),
        )
        self._actions.grid(row=1, column=0, sticky="ew")
        self._actions.set_enabled(False, False, False)

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color=theme.BACKGROUND, corner_radius=0)
        footer.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=theme.PADDING,
            pady=(theme.GAP, 12),
        )
        footer.grid_columnconfigure(0, weight=1)

        self._status = StatusBar(footer)
        self._status.grid(row=0, column=0, sticky="w")

        PillButton(
            footer,
            "Rafraîchir",
            command=self.reload,
            height=34,
            width=130,
            font_size=theme.FONT_SMALL,
        ).grid(row=0, column=1, sticky="e")

    # --- Données -----------------------------------------------------------

    def reload(self) -> None:
        """Recharge l'état depuis le binaire C++."""
        self._cancel_search()
        try:
            self._backend.refresh()
        except BackendError as error:
            self._items = []
            self._list.set_items([])
            self._info.set_title(INFO_TITLES[self._tab_index])
            self._info.set_message("Données indisponibles.")
            self._actions.set_enabled(False, False, False)
            self._status.set_status(f"Erreur : {error}")
            return
        self._refresh()

    def _refresh(self) -> None:
        previous = self._current_item()
        needle = normalize(self._search.get()).strip()

        source = self._source()
        self._items = [item for item in source if self._matches(item, needle)]

        if not self._items:
            self._list.set_items([])
            self._info.set_title(INFO_TITLES[self._tab_index])
            self._info.set_message(self._empty_message(needle))
            self._actions.set_enabled(False, False, False)
            self._selected = 0
            self._status.set_status(self._summary(needle))
            return

        index = 0
        if previous is not None:
            for position, item in enumerate(self._items):
                if self._key(item) == self._key(previous):
                    index = position
                    break
        self._list.set_items([self._label(item) for item in self._items], select=index)
        self._status.set_status(self._summary(needle))

    def _source(self) -> list[Book | User]:
        return self._backend.books if self._tab_index == 0 else self._backend.users

    def _summary(self, needle: str) -> str:
        stats = self._backend.stats
        base = (
            f"{stats.books} livres · {stats.available} disponibles · "
            f"{stats.borrowed} empruntés · {stats.users} utilisateurs"
        )
        if needle:
            count = len(self._items)
            plural = "s" if count != 1 else ""
            base = f"{count} résultat{plural} sur {len(self._source())} — {base}"
        return f"{base} — lecture seule"

    def _empty_message(self, needle: str) -> str:
        if needle:
            return f"Aucun résultat pour « {self._search.get().strip()} »."
        if self._tab_index == 0:
            return "Aucun livre dans la bibliothèque."
        return "Aucun utilisateur enregistré."

    @staticmethod
    def _matches(item: Book | User, needle: str) -> bool:
        if not needle:
            return True
        if isinstance(item, Book):
            values = (item.title, item.author, item.isbn)
        else:
            values = (item.name, item.user_id)
        return any(needle in normalize(value) for value in values if value)

    @staticmethod
    def _label(item: Book | User) -> str:
        return item.title if isinstance(item, Book) else item.name

    @staticmethod
    def _key(item: Book | User) -> str:
        return item.isbn if isinstance(item, Book) else item.user_id

    def _current_item(self) -> Book | User | None:
        if 0 <= self._selected < len(self._items):
            return self._items[self._selected]
        return None

    # --- Interactions ------------------------------------------------------

    def _on_tab(self, index: int, _label: str) -> None:
        self._cancel_search()
        self._tab_index = index
        self._selected = 0
        self._search.clear()
        self._search.set_placeholder(SEARCH_PLACEHOLDERS[index])
        self._refresh()

    def _on_search(self, _text: str) -> None:
        # Léger différé : on évite de refiltrer la liste à chaque frappe.
        self._cancel_search()
        self._search_job = self.after(120, self._run_search)

    def _run_search(self) -> None:
        self._search_job = None
        self._refresh()

    def _cancel_search(self) -> None:
        if self._search_job is not None:
            self.after_cancel(self._search_job)
            self._search_job = None

    def _on_row_select(self, index: int) -> None:
        if not 0 <= index < len(self._items):
            return
        self._selected = index
        item = self._items[index]

        self._info.set_title(INFO_TITLES[self._tab_index])
        self._info.set_fields(
            self._book_fields(item) if isinstance(item, Book) else self._user_fields(item)
        )
        # Lecture seule pour l'instant : aucune action disponible.
        self._actions.set_enabled(False, False, False)

    def _book_fields(self, book: Book) -> list[tuple[str, str]]:
        if book.available:
            state = "Disponible"
        else:
            state = f"Emprunté par {self._backend.borrower_name(book)}"
        return [
            ("Auteur", book.author),
            ("ISBN", book.isbn),
            ("État", state),
        ]

    def _user_fields(self, user: User) -> list[tuple[str, str]]:
        loans = self._backend.loans_of(user)
        titles = " · ".join(book.title for book in loans) if loans else "Aucun"
        count = str(len(loans)) if loans else "Aucun"
        return [
            ("Identifiant", user.user_id),
            ("Emprunts", count),
            ("Ouvrages", titles),
        ]
