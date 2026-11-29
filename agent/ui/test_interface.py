"""Interface de test : maquette interactive et galerie de composants.

Aucune donnée n'est lue ni écrite sur le disque : tout est en mémoire, pour
valider le rendu et les interactions avant de câbler le backend C++.

Lancement :
    python test_interface.py
"""

from __future__ import annotations

import unicodedata

import customtkinter as ctk

import theme
from components import (
    ActionBar,
    InfoPanel,
    ListPanel,
    ListRow,
    PillButton,
    SearchField,
    StatusBar,
    TabBar,
)

TABS = (
    ("livres", "Livre", "Info livre"),
    ("utilisateurs", "Utilisateur", "Info utilisateur"),
    ("autres", "Autre", "Info autre"),
)

DATA = {
    "livres": [
        {"titre": "Le Petit Prince", "auteur": "Antoine de Saint-Exupéry", "isbn": "978-2-07-061275-8", "emprunteur": None},
        {"titre": "1984", "auteur": "George Orwell", "isbn": "978-2-07-036822-8", "emprunteur": "Camille Roy"},
        {"titre": "L'Étranger", "auteur": "Albert Camus", "isbn": "978-2-07-036002-4", "emprunteur": None},
        {"titre": "Dune", "auteur": "Frank Herbert", "isbn": "978-2-266-32070-1", "emprunteur": None},
        {"titre": "Les Misérables", "auteur": "Victor Hugo", "isbn": "978-2-253-09633-7", "emprunteur": "Léa Tremblay"},
        {"titre": "Fahrenheit 451", "auteur": "Ray Bradbury", "isbn": "978-2-07-041573-1", "emprunteur": None},
        {"titre": "Le Nom de la rose", "auteur": "Umberto Eco", "isbn": "978-2-253-01429-4", "emprunteur": None},
        {"titre": "La Horde du Contrevent", "auteur": "Alain Damasio", "isbn": "978-2-226-25701-6", "emprunteur": None},
    ],
    "utilisateurs": [
        {"nom": "Camille Roy", "identifiant": "U-0042"},
        {"nom": "Léa Tremblay", "identifiant": "U-0117"},
        {"nom": "Samir Haddad", "identifiant": "U-0203"},
        {"nom": "Noémie Gagnon", "identifiant": "U-0288"},
        {"nom": "Thomas Beaulieu", "identifiant": "U-0311"},
    ],
    "autres": [
        {"nom": "Salle de lecture", "description": "22 places assises, ouverte de 8 h à 21 h."},
        {"nom": "Poste informatique", "description": "Catalogue public, deux postes disponibles."},
        {"nom": "Boîte de retour", "description": "Retour des ouvrages 24 h/24, à l'entrée."},
    ],
}

PALETTE = (
    ("Fond", theme.BACKGROUND),
    ("Surface", theme.SURFACE),
    ("Bouton", theme.BUTTON),
    ("Actif", theme.ACTIVE),
    ("Clair", theme.ON_DARK),
)


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", str(value))
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").lower()


class TestInterface(ctk.CTk):
    """Fenêtre de test : vue « écran » et vue « galerie »."""

    def __init__(self) -> None:
        super().__init__()

        self.title("Interface de test — Gestion de bibliothèque")
        theme.apply(self)
        theme.center(self)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._tab_index = 0
        self._selected = 0
        self._items: list[dict] = []

        self._container = ctk.CTkFrame(self, fg_color=theme.BACKGROUND, corner_radius=0)
        self._container.grid(row=0, column=0, sticky="nsew")
        self._container.grid_rowconfigure(0, weight=1)
        self._container.grid_columnconfigure(0, weight=1)

        self._screen = self._build_screen()
        self._gallery = self._build_gallery()
        for view in (self._screen, self._gallery):
            view.grid(row=0, column=0, sticky="nsew")

        self.show_screen()
        self._refresh()
        self._status.set_status("Données factices — aucune écriture sur le disque.")

    # --- Vues --------------------------------------------------------------

    def show_screen(self) -> None:
        # CTkScrollableFrame est un cadre interne : on joue sur la grille plutôt
        # que sur l'ordre d'empilement pour basculer de vue.
        self._gallery.grid_remove()
        self._screen.grid()

    def show_gallery(self) -> None:
        self._screen.grid_remove()
        self._gallery.grid()
        self._gallery.lift()

    # --- Construction de la maquette --------------------------------------

    def _build_screen(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self._container, fg_color=theme.BACKGROUND, corner_radius=0)
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(
            view,
            fg_color=theme.SURFACE,
            corner_radius=theme.RADIUS_PANEL,
            height=theme.TOPBAR_HEIGHT,
        )
        header.grid(row=0, column=0, sticky="ew", padx=theme.PADDING, pady=(theme.PADDING, theme.GAP))
        header.grid_columnconfigure(1, weight=1)
        header.grid_propagate(False)

        self._tabbar = TabBar(
            header,
            [label for _, label, _ in TABS],
            on_select=self._on_tab,
            height=theme.TOPBAR_HEIGHT,
        )
        self._tabbar.grid(row=0, column=0, sticky="w")

        self._search = SearchField(header, on_change=self._on_search)
        self._search.grid(row=0, column=1, sticky="ew", padx=(theme.GAP, 13), pady=13)

        body = ctk.CTkFrame(view, fg_color=theme.BACKGROUND, corner_radius=0)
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

        self._info = InfoPanel(side, title=TABS[0][2])
        self._info.grid(row=0, column=0, sticky="nsew", pady=(0, theme.GAP))

        self._actions = ActionBar(
            side,
            (
                ("Emprunter", self._borrow),
                ("Retourner", self._return),
                ("Supprimer", self._delete),
            ),
        )
        self._actions.grid(row=1, column=0, sticky="ew")

        footer = ctk.CTkFrame(view, fg_color=theme.BACKGROUND, corner_radius=0)
        footer.grid(row=2, column=0, sticky="ew", padx=theme.PADDING, pady=(theme.GAP, 12))
        footer.grid_columnconfigure(0, weight=1)

        self._status = StatusBar(footer)
        self._status.grid(row=0, column=0, sticky="w")

        PillButton(
            footer,
            "Galerie de composants",
            command=self.show_gallery,
            height=34,
            width=180,
            font_size=theme.FONT_SMALL,
        ).grid(row=0, column=1, sticky="e")

        return view

    # --- Construction de la galerie ---------------------------------------

    def _build_gallery(self) -> ctk.CTkScrollableFrame:
        view = ctk.CTkScrollableFrame(
            self._container,
            fg_color=theme.BACKGROUND,
            corner_radius=0,
            scrollbar_fg_color=theme.BACKGROUND,
            scrollbar_button_color=theme.BUTTON,
            scrollbar_button_hover_color=theme.BUTTON_HOVER,
        )
        view.grid_columnconfigure(0, weight=1)

        row = 0
        head = ctk.CTkFrame(view, fg_color="transparent")
        head.grid(row=row, column=0, sticky="ew", padx=theme.PADDING, pady=(theme.PADDING, theme.GAP))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            head,
            text="Galerie de composants",
            font=theme.font(theme.FONT_TITLE, "bold"),
            text_color=theme.ACTIVE,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        PillButton(
            head,
            "← Retour à l'écran",
            command=self.show_screen,
            height=40,
            width=190,
        ).grid(row=0, column=1, sticky="e")
        row += 1

        row = self._gallery_palette(view, row)
        row = self._gallery_buttons(view, row)
        row = self._gallery_search(view, row)
        row = self._gallery_tabs(view, row)
        row = self._gallery_rows(view, row)
        row = self._gallery_info(view, row)
        row = self._gallery_actions(view, row)
        return view

    def _section(self, parent, row: int, title: str, surface: bool = True) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=theme.SURFACE if surface else theme.BACKGROUND,
            corner_radius=theme.RADIUS_PANEL,
        )
        card.grid(row=row, column=0, sticky="ew", padx=theme.PADDING, pady=(0, theme.GAP))
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            card,
            text=title,
            font=theme.font(theme.FONT_BODY, "bold"),
            text_color=theme.ON_DARK if surface else theme.ACTIVE,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=theme.PADDING, pady=(theme.GAP, 8))
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.grid(row=1, column=0, sticky="ew", padx=theme.PADDING, pady=(0, theme.PADDING))
        return content

    @staticmethod
    def _uniform_columns(content: ctk.CTkFrame, count: int) -> None:
        """Colonnes de largeur identique pour aligner les états côte à côte."""
        for index in range(count):
            content.grid_columnconfigure(index, weight=1, uniform="cells")

    @staticmethod
    def _caption(parent, text: str) -> ctk.CTkLabel:
        return ctk.CTkLabel(
            parent,
            text=text,
            font=theme.font(theme.FONT_SMALL),
            text_color=theme.ON_DARK,
        )

    def _gallery_palette(self, parent, row: int) -> int:
        content = self._section(parent, row, "Palette")
        self._uniform_columns(content, len(PALETTE))
        for index, (name, color) in enumerate(PALETTE):
            cell = ctk.CTkFrame(content, fg_color="transparent")
            cell.grid(row=0, column=index, padx=(0, 12), sticky="nsew")
            cell.grid_columnconfigure(0, weight=1)
            chip = ctk.CTkFrame(
                cell,
                fg_color=color,
                corner_radius=10,
                height=50,
                border_width=1,
                border_color=theme.BUTTON,
            )
            chip.grid(row=0, column=0, sticky="ew")
            chip.grid_propagate(False)
            self._caption(cell, f"{name}  {color}").grid(row=1, column=0, pady=(4, 0))
        return row + 1

    def _gallery_buttons(self, parent, row: int) -> int:
        content = self._section(parent, row, "PillButton — variantes")
        states = (
            ("button", "normal"),
            ("hover", "survol"),
            ("selected", "sélectionné"),
            ("button", "désactivé"),
        )
        self._uniform_columns(content, len(states))
        for index, (variant, caption) in enumerate(states):
            cell = ctk.CTkFrame(content, fg_color="transparent")
            cell.grid(row=0, column=index, padx=(0, 12), sticky="nsew")
            cell.grid_columnconfigure(0, weight=1)
            button = PillButton(cell, "Livre", variant=variant)
            button.grid(row=0, column=0, sticky="ew")
            if caption == "désactivé":
                button.set_enabled(False)
            self._caption(cell, caption).grid(row=1, column=0, pady=(4, 0))
        return row + 1

    def _gallery_search(self, parent, row: int) -> int:
        content = self._section(parent, row, "SearchField")
        self._uniform_columns(content, 2)
        empty = SearchField(content)
        empty.grid(row=0, column=0, padx=(0, 12), sticky="ew")
        self._caption(content, "invite").grid(row=1, column=0, pady=(4, 0), sticky="w")

        filled = SearchField(content)
        filled.insert(0, "Dune")
        filled.grid(row=0, column=1, sticky="ew")
        self._caption(content, "rempli").grid(row=1, column=1, pady=(4, 0), sticky="w")
        return row + 1

    def _gallery_tabs(self, parent, row: int) -> int:
        content = self._section(parent, row, "TabBar")
        TabBar(content, ("Livre", "Utilisateur", "Autre")).grid(
            row=0, column=0, pady=(0, 8), sticky="w"
        )
        TabBar(content, ("Livre", "Utilisateur", "Autre"), active=1).grid(
            row=1, column=0, sticky="w"
        )
        self._caption(content, "2ᵉ onglet actif sur un panneau de même couleur").grid(
            row=2, column=0, sticky="w", pady=(6, 0)
        )
        return row + 1

    def _gallery_rows(self, parent, row: int) -> int:
        content = self._section(parent, row, "ListRow — états")
        self._uniform_columns(content, 3)
        for index, (caption, variant) in enumerate(
            (("sélectionné", "selected"), ("normal", "button"), ("survol", "hover"))
        ):
            cell = ctk.CTkFrame(content, fg_color="transparent")
            cell.grid(row=0, column=index, padx=(0, 12), sticky="nsew")
            cell.grid_columnconfigure(0, weight=1)
            ListRow(cell, "Livre", variant=variant).grid(row=0, column=0, sticky="ew")
            self._caption(cell, caption).grid(row=1, column=0, pady=(4, 0))
        return row + 1

    def _gallery_info(self, parent, row: int) -> int:
        content = self._section(parent, row, "InfoPanel — vide et rempli", surface=False)
        self._uniform_columns(content, 2)

        empty = InfoPanel(content, title="Info livre", height=250)
        empty.grid(row=0, column=0, sticky="nsew", padx=(0, theme.GAP))
        empty.set_message("Aucune sélection.")

        filled = InfoPanel(content, title="Info livre", height=250)
        filled.grid(row=0, column=1, sticky="nsew")
        filled.set_fields(
            (
                ("Auteur", "Frank Herbert"),
                ("ISBN", "978-2-266-32070-1"),
                ("État", "Disponible"),
            )
        )
        return row + 1

    def _gallery_actions(self, parent, row: int) -> int:
        content = self._section(parent, row, "ActionBar — actif et désactivé", surface=False)
        self._uniform_columns(content, 2)

        enabled = ActionBar(
            content,
            (("Emprunter", lambda: None), ("Retourner", lambda: None), ("Supprimer", lambda: None)),
        )
        enabled.grid(row=0, column=0, sticky="nsew", padx=(0, theme.GAP))

        disabled = ActionBar(
            content,
            (("Emprunter", lambda: None), ("Retourner", lambda: None), ("Supprimer", lambda: None)),
        )
        disabled.grid(row=0, column=1, sticky="nsew")
        disabled.set_enabled(False, False, False)
        return row + 1

    # --- Données et interactions ------------------------------------------

    def _on_tab(self, index: int, _label: str) -> None:
        self._tab_index = index
        self._search.clear()
        self._refresh()

    def _on_search(self, _text: str) -> None:
        self._refresh()

    def _matches(self, item: dict, query: str) -> bool:
        needle = _normalize(query).strip()
        if not needle:
            return True
        return any(
            needle in _normalize(value)
            for value in item.values()
            if isinstance(value, str)
        )

    def _label(self, item: dict) -> str:
        return item.get("titre") or item.get("nom") or "?"

    def _refresh(self, select: int = 0) -> None:
        key = TABS[self._tab_index][0]
        self._items = [
            item for item in DATA[key] if self._matches(item, self._search.get())
        ]

        if not self._items:
            self._list.set_items([])
            self._info.set_title(TABS[self._tab_index][2])
            self._info.set_message("Aucun élément ne correspond à cette recherche.")
            self._actions.set_enabled(False, False, False)
            self._status.set_status("Aucun résultat.")
            return

        self._list.set_items([self._label(item) for item in self._items])
        self._list.select(min(select, len(self._items) - 1))

    def _on_row_select(self, index: int) -> None:
        if not 0 <= index < len(self._items):
            return
        self._selected = index
        key = TABS[self._tab_index][0]
        item = self._items[index]

        self._info.set_title(TABS[self._tab_index][2])
        self._info.set_fields(self._fields(key, item))

        if key == "livres":
            borrowed = item["emprunteur"] is not None
            self._actions.set_enabled(not borrowed, borrowed, True)
        else:
            self._actions.set_enabled(False, False, True)

    def _fields(self, key: str, item: dict) -> list[tuple[str, str]]:
        if key == "livres":
            state = (
                "Disponible"
                if item["emprunteur"] is None
                else f"Emprunté par {item['emprunteur']}"
            )
            return [("Auteur", item["auteur"]), ("ISBN", item["isbn"]), ("État", state)]
        if key == "utilisateurs":
            loans = [book["titre"] for book in DATA["livres"] if book["emprunteur"] == item["nom"]]
            return [
                ("Identifiant", item["identifiant"]),
                ("Emprunts", "\n".join(loans) if loans else "Aucun"),
            ]
        return [("Description", item["description"])]

    def _current(self) -> dict | None:
        if not self._items:
            return None
        return self._items[self._selected]

    def _borrow(self) -> None:
        if TABS[self._tab_index][0] != "livres":
            return
        item = self._current()
        if item is None or item["emprunteur"] is not None:
            return
        item["emprunteur"] = "Vous"
        self._status.set_status(f"« {item['titre']} » emprunté.")
        self._on_row_select(self._selected)

    def _return(self) -> None:
        if TABS[self._tab_index][0] != "livres":
            return
        item = self._current()
        if item is None or item["emprunteur"] is None:
            return
        item["emprunteur"] = None
        self._status.set_status(f"« {item['titre']} » retourné.")
        self._on_row_select(self._selected)

    def _delete(self) -> None:
        item = self._current()
        if item is None:
            return
        key = TABS[self._tab_index][0]
        DATA[key].remove(item)
        self._status.set_status(f"« {self._label(item)} » supprimé.")
        self._refresh(select=self._selected)


def main() -> None:
    ctk.set_appearance_mode("light")
    app = TestInterface()
    app.mainloop()


if __name__ == "__main__":
    main()
