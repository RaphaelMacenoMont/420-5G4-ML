"""Fenêtre principale : livres et utilisateurs lus via le binaire C++.

L'ajout de livre et d'utilisateur (`--add-book`, `--add-user`), l'emprunt
(`--checkout`), le retour (`--return`) et la suppression de livre
(`--remove-book`) sont branchés.
"""

from __future__ import annotations

import customtkinter as ctk

import theme
from backend import BackendError, Book, LibraryBackend, User, normalize
from components import (
    ActionBar,
    FilterBar,
    FormDialog,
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
BOOK_FILTERS = ("Tous", "Disponibles", "Empruntés")
FILTER_ALL, FILTER_AVAILABLE, FILTER_BORROWED = range(len(BOOK_FILTERS))


class MainWindow(ctk.CTk):
    """Fenêtre principale de l'application de gestion de bibliothèque."""

    def __init__(self, backend: LibraryBackend) -> None:
        super().__init__()

        self._backend = backend
        self._tab_index = 0
        self._selected = 0
        self._items: list[Book | User] = []
        self._filter_index = FILTER_ALL
        self._search_job: str | None = None
        self._notice: str | None = None
        # Dernier utilisateur consulté : sert à préremplir le dialogue d'emprunt.
        self._last_user_id = ""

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
        self._search.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(theme.GAP, theme.GAP),
            pady=13,
        )

        self._backup_button = PillButton(
            header,
            "Sauvegarder",
            command=self._backup,
            width=130,
        )
        self._backup_button.grid(row=0, column=2, sticky="e", padx=(0, 13), pady=13)

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color=theme.BACKGROUND, corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew", padx=theme.PADDING)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=2, uniform="body")
        body.grid_columnconfigure(1, weight=1, minsize=330, uniform="body")

        left = ctk.CTkFrame(body, fg_color=theme.BACKGROUND, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, theme.GAP))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self._filters = FilterBar(
            left,
            BOOK_FILTERS,
            on_change=self._on_filter,
            active=self._filter_index,
        )
        self._filters.grid(row=0, column=0, sticky="w", pady=(0, theme.GAP - 2))

        self._list = ListPanel(left, on_select=self._on_row_select)
        self._list.grid(row=1, column=0, sticky="nsew")

        side = ctk.CTkFrame(body, fg_color=theme.BACKGROUND, corner_radius=0)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_rowconfigure(0, weight=1)
        side.grid_columnconfigure(0, weight=1)

        self._info = InfoPanel(side, title=INFO_TITLES[0])
        self._info.grid(row=0, column=0, sticky="nsew", pady=(0, theme.GAP))

        self._actions = ActionBar(
            side,
            (
                ("Emprunter", self._borrow),
                ("Retourner", self._return_book),
                ("Supprimer", self._delete_book),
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
        self._status.grid(row=0, column=0, sticky="w", padx=(0, theme.GAP))

        self._add_book_button = PillButton(
            footer,
            "Ajouter un livre",
            command=self._add_book,
            height=34,
            width=160,
            font_size=theme.FONT_SMALL,
        )
        self._add_book_button.grid(row=0, column=1, sticky="e", padx=(0, theme.GAP))

        self._add_user_button = PillButton(
            footer,
            "Ajouter un utilisateur",
            command=self._add_user,
            height=34,
            width=180,
            font_size=theme.FONT_SMALL,
        )
        self._add_user_button.grid(row=0, column=1, sticky="e", padx=(0, theme.GAP))
        self._add_user_button.grid_remove()

        PillButton(
            footer,
            "Rafraîchir",
            command=self.reload,
            height=34,
            width=130,
            font_size=theme.FONT_SMALL,
        ).grid(row=0, column=2, sticky="e")

    # --- Données -----------------------------------------------------------

    def reload(self, notice: str | None = None) -> None:
        """Recharge l'état depuis le binaire C++."""
        self._cancel_search()
        self._notice = notice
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

    def _backup(self) -> None:
        """Crée les fichiers `.backup` à côté des fichiers de données."""
        try:
            self._backend.backup()
        except BackendError as error:
            self._status.set_status(f"Erreur : {error}")
            return
        self._cancel_search()
        self._notice = "Sauvegarde créée"
        self._refresh()

    def _refresh(self) -> None:
        previous = self._current_item()
        needle = normalize(self._search.get()).strip()

        source = self._source()
        self._items = [
            item
            for item in source
            if self._passes_filter(item) and self._matches(item, needle)
        ]

        if not self._items:
            self._list.set_items([])
            self._info.set_title(INFO_TITLES[self._tab_index])
            self._info.set_message(self._empty_message(needle))
            self._actions.set_enabled(False, False, False)
            self._selected = 0
            self._status.set_status(self._summary(needle))
            return

        # Si l'élément précédent a quitté la liste (filtre ou action), on garde
        # la position atteinte plutôt que de revenir en haut.
        index = min(self._selected, len(self._items) - 1)
        if previous is not None:
            for position, item in enumerate(self._items):
                if self._key(item) == self._key(previous):
                    index = position
                    break
        self._list.set_items([self._label(item) for item in self._items], select=index)
        self._status.set_status(self._summary(needle))

    def _source(self) -> list[Book | User]:
        return self._backend.books if self._tab_index == 0 else self._backend.users

    def _passes_filter(self, item: Book | User) -> bool:
        """Applique le filtre d'état de l'onglet Livre (sans effet ailleurs)."""
        if self._tab_index != 0 or not isinstance(item, Book):
            return True
        if self._filter_index == FILTER_AVAILABLE:
            return item.available
        if self._filter_index == FILTER_BORROWED:
            return not item.available
        return True

    @property
    def _filter_active(self) -> bool:
        return self._tab_index == 0 and self._filter_index != FILTER_ALL

    def _summary(self, needle: str) -> str:
        stats = self._backend.stats
        base = (
            f"{stats.books} livres · {stats.available} disponibles · "
            f"{stats.borrowed} empruntés · {stats.users} utilisateurs"
        )
        if needle or self._filter_active:
            count = len(self._items)
            plural = "s" if count != 1 else ""
            result = f"{count} résultat{plural} sur {len(self._source())}"
            # En cas de message d'action, on garde les compteurs globaux : la
            # ligne complète déborderait de la barre de statut.
            if self._notice:
                return f"{self._notice} — {base}"
            return f"{result} — {base}"
        if self._notice:
            return f"{self._notice} — {base}"
        return base

    def _empty_message(self, needle: str) -> str:
        if needle:
            return f"Aucun résultat pour « {self._search.get().strip()} »."
        if self._tab_index == 0:
            if self._filter_index == FILTER_AVAILABLE:
                return "Aucun livre disponible."
            if self._filter_index == FILTER_BORROWED:
                return "Aucun livre emprunté."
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
        self._notice = None
        self._search.clear()
        self._search.set_placeholder(SEARCH_PLACEHOLDERS[index])
        if index == 0:
            self._filters.grid()
            self._add_book_button.grid()
            self._add_user_button.grid_remove()
        else:
            self._filters.grid_remove()
            self._add_book_button.grid_remove()
            self._add_user_button.grid()
        self._refresh()

    def _on_filter(self, index: int) -> None:
        self._filter_index = index
        self._notice = None
        self._refresh()

    def _on_search(self, _text: str) -> None:
        # Léger différé : on évite de refiltrer la liste à chaque frappe.
        self._notice = None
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
        if isinstance(item, User):
            self._last_user_id = item.user_id
        # Emprunter ne concerne que les livres disponibles et suppose au moins
        # un utilisateur, retourner les livres empruntés, supprimer les livres.
        self._actions.set_enabled(
            isinstance(item, Book) and item.available and bool(self._backend.users),
            isinstance(item, Book) and not item.available,
            isinstance(item, Book),
        )

    def _add_book(self) -> None:
        FormDialog(
            self,
            "Ajouter un livre",
            (
                ("Titre", "Titre du livre"),
                ("Auteur", "Auteur du livre"),
                ("ISBN", "ISBN du livre"),
            ),
            on_submit=self._submit_book,
        ).open()

    def _submit_book(self, values: list[str]) -> str | None:
        """Crée le livre ; renvoie le message d'erreur à afficher, ou None."""
        title, author, isbn = values
        if not title or not author or not isbn:
            return "Le titre, l'auteur et l'ISBN sont obligatoires."
        try:
            self._backend.add_book(title, author, isbn)
        except BackendError as error:
            return str(error)

        self._search.clear()
        self.reload(notice=f"Livre ajouté : {title}")
        self._reveal(isbn)
        return None

    def _add_user(self) -> None:
        FormDialog(
            self,
            "Ajouter un utilisateur",
            (
                ("Nom", "Nom de l'utilisateur"),
                ("Identifiant", "Identifiant de l'utilisateur"),
            ),
            on_submit=self._submit_user,
        ).open()

    def _submit_user(self, values: list[str]) -> str | None:
        """Crée l'utilisateur ; renvoie le message d'erreur à afficher, ou None."""
        name, user_id = values
        if not name or not user_id:
            return "Le nom et l'identifiant sont obligatoires."
        try:
            self._backend.add_user(name, user_id)
        except BackendError as error:
            return str(error)

        self._search.clear()
        self.reload(notice=f"Utilisateur ajouté : {name}")
        self._reveal(user_id)
        return None

    def _borrow(self) -> None:
        item = self._current_item()
        users = sorted(
            self._backend.users,
            key=lambda user: (normalize(user.name), user.user_id),
        )
        if not isinstance(item, Book) or not item.available or not users:
            return
        FormDialog(
            self,
            "Emprunter un livre",
            (),
            on_submit=self._submit_borrow,
            submit_label="Emprunter",
            message=f"« {item.title} » — ISBN {item.isbn}",
            initial=(self._last_user_id,),
            select=(
                "Utilisateur",
                tuple((f"{user.name} ({user.user_id})", user.user_id) for user in users),
            ),
        ).open()

    def _submit_borrow(self, values: list[str]) -> str | None:
        """Enregistre l'emprunt ; renvoie le message d'erreur à afficher, ou None."""
        item = self._current_item()
        if not isinstance(item, Book):
            return "Aucun livre sélectionné."
        user_id = values[0].strip() if values else ""
        if not user_id:
            return "L'identifiant de l'utilisateur est obligatoire."
        try:
            self._backend.checkout(item.isbn, user_id)
        except BackendError as error:
            return str(error)

        user = self._backend.user(user_id)
        borrower = user.name if user is not None else user_id
        self._last_user_id = user_id
        self.reload(notice=f"Livre emprunté : {item.title} — {borrower}")
        self._reveal(item.isbn)
        return None

    def _return_book(self) -> None:
        item = self._current_item()
        if not isinstance(item, Book) or item.available:
            return
        FormDialog(
            self,
            "Retourner un livre",
            (),
            on_submit=self._submit_return,
            submit_label="Retourner",
            message=(
                f"Retourner « {item.title} » ?\n"
                f"Emprunté par {self._backend.borrower_name(item)}."
            ),
        ).open()

    def _submit_return(self, _values: list[str]) -> str | None:
        """Enregistre le retour ; renvoie le message d'erreur à afficher, ou None."""
        item = self._current_item()
        if not isinstance(item, Book):
            return "Aucun livre sélectionné."
        isbn, title = item.isbn, item.title
        try:
            self._backend.return_book(isbn)
        except BackendError as error:
            return str(error)

        self.reload(notice=f"Livre retourné : {title}")
        self._reveal(isbn)
        return None

    def _reveal(self, key: str) -> None:
        """Sélectionne et amène dans la vue l'élément dont la clé est `key`."""
        index = next(
            (
                position
                for position, item in enumerate(self._items)
                if self._key(item) == key
            ),
            None,
        )
        # Sous un filtre actif, l'élément peut ne plus être affiché : on garde
        # alors la position voisine plutôt que de revenir au début.
        if index is None:
            index = min(self._selected, len(self._items) - 1)
        if index < 0:
            return
        self._list.select(index)
        self._list.see(index)

    def _delete_book(self) -> None:
        item = self._current_item()
        if not isinstance(item, Book):
            return
        FormDialog(
            self,
            "Supprimer un livre",
            (),
            on_submit=self._submit_delete,
            submit_label="Supprimer",
            message=(
                f"Supprimer « {item.title} » de la bibliothèque ?\n"
                "Cette action est définitive."
            ),
        ).open()

    def _submit_delete(self, _values: list[str]) -> str | None:
        """Supprime le livre sélectionné ; renvoie l'erreur éventuelle."""
        item = self._current_item()
        if not isinstance(item, Book):
            return "Aucun livre sélectionné."
        index = self._selected
        title = item.title
        try:
            self._backend.remove_book(item.isbn)
        except BackendError as error:
            return str(error)

        self.reload(notice=f"Livre supprimé : {title}")
        if self._items:
            position = min(index, len(self._items) - 1)
            self._list.select(position)
            self._list.see(position)
        return None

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
