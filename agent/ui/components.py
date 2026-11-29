"""Composants réutilisables de l'interface, calqués sur MaquetteUI.png.

Chaque composant est autonome : il reçoit ses données et ses callbacks, et
expose des méthodes `set_...()` pour changer d'état sans reconstruire le widget.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Sequence

import customtkinter as ctk

import theme

VARIANTS = {
    "surface": (theme.SURFACE, theme.SURFACE_HOVER, theme.ACTIVE),
    "button": (theme.BUTTON, theme.BUTTON_HOVER, theme.ON_DARK),
    "hover": (theme.BUTTON_HOVER, theme.BUTTON_HOVER, theme.ON_DARK),
    "selected": (theme.ACTIVE, theme.ACTIVE_HOVER, theme.ON_DARK),
}


class PillButton(ctk.CTkButton):
    """Bouton entièrement arrondi, décliné en variantes du thème."""

    def __init__(
        self,
        master,
        text: str,
        command: Callable | None = None,
        variant: str = "button",
        height: int = theme.PILL_HEIGHT,
        width: int = 140,
        font_size: int = theme.FONT_LABEL,
        anchor: str = "center",
        **kwargs,
    ) -> None:
        fg, hover, text_color = VARIANTS[variant]
        super().__init__(
            master,
            text=text,
            command=command,
            width=width,
            height=height,
            corner_radius=theme.pill_radius(height),
            fg_color=fg,
            hover_color=hover,
            text_color=text_color,
            text_color_disabled=theme.DISABLED_TEXT,
            font=theme.font(font_size),
            anchor=anchor,
            border_width=0,
            **kwargs,
        )
        self._variant = variant

    @property
    def variant(self) -> str:
        return self._variant

    def set_variant(self, variant: str) -> None:
        if variant == self._variant:
            return
        fg, hover, text_color = VARIANTS[variant]
        self._variant = variant
        self.configure(fg_color=fg, hover_color=hover, text_color=text_color)

    def set_selected(self, selected: bool) -> None:
        self.set_variant("selected" if selected else "button")

    def set_enabled(self, enabled: bool) -> None:
        self.configure(state="normal" if enabled else "disabled")


class ListRow(PillButton):
    """Ligne-pilule de la liste (texte aligné à gauche)."""

    def __init__(
        self,
        master,
        text: str,
        command: Callable | None = None,
        width: int = 200,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            text,
            command=command,
            height=theme.ROW_HEIGHT,
            width=width,
            anchor="w",
            **kwargs,
        )


class SearchField(ctk.CTkEntry):
    """Champ de recherche blanc, arrondi, avec texte d'invite."""

    def __init__(
        self,
        master,
        on_change: Callable[[str], None] | None = None,
        placeholder: str = "Rechercher",
        width: int = 280,
        height: int = theme.PILL_HEIGHT,
    ) -> None:
        self._on_change = on_change
        super().__init__(
            master,
            placeholder_text=placeholder,
            width=width,
            height=height,
            corner_radius=theme.pill_radius(height),
            fg_color=theme.ON_DARK,
            text_color=theme.ACTIVE,
            placeholder_text_color=theme.BUTTON,
            border_width=0,
            font=theme.font(theme.FONT_LABEL),
        )
        # Pas de textvariable : customtkinter n'active pas le texte d'invite
        # lorsqu'une variable est associée au champ.
        self.bind("<KeyRelease>", self._handle_change)

    def _handle_change(self, _event=None) -> None:
        if self._on_change is not None:
            self._on_change(self.get())

    def clear(self) -> None:
        """Vide le champ et réaffiche le texte d'invite.

        `CTkEntry.delete()` ne remet pas l'invite lorsque le champ a déjà reçu
        le focus une fois : on la réactive donc nous-mêmes, mais uniquement si
        le curseur n'est pas réellement dans le champ (sinon la frappe suivante
        s'ajouterait au texte d'invite).
        """
        self.delete(0, "end")
        if self.focus_get() is not self._entry:
            self._activate_placeholder()

    def set_placeholder(self, text: str) -> None:
        """Change le texte d'invite sans toucher au contenu saisi.

        On modifie l'attribut directement au lieu d'utiliser
        `configure(placeholder_text=...)` : ce dernier active l'invite même
        quand le champ vide a le focus, et la frappe suivante s'y ajouterait.
        """
        self._placeholder_text = text
        if self._placeholder_text_active:
            self._entry.delete(0, "end")
            self._entry.insert(0, text)


class TabBar(ctk.CTkFrame):
    """Barre d'onglets en pilules, un seul onglet actif à la fois."""

    def __init__(
        self,
        master,
        tabs: Sequence[str],
        on_select: Callable[[int, str], None] | None = None,
        active: int = 0,
        height: int = theme.TOPBAR_HEIGHT,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE,
            corner_radius=theme.RADIUS_PANEL,
            height=height,
            **kwargs,
        )
        self._on_select = on_select
        self._buttons: list[PillButton] = []
        self._index = 0
        pad = (height - theme.PILL_HEIGHT) // 2
        for index, label in enumerate(tabs):
            button = PillButton(
                self,
                label,
                command=lambda i=index: self.select(i),
                width=126,
            )
            button.pack(
                side="left",
                padx=(theme.GAP if index else pad, 0),
                pady=pad,
            )
            self._buttons.append(button)
        if self._buttons:
            self.select(active, notify=False)

    @property
    def active(self) -> int:
        return self._index

    def select(self, index: int, notify: bool = True) -> None:
        if not 0 <= index < len(self._buttons):
            return
        self._index = index
        for i, button in enumerate(self._buttons):
            button.set_selected(i == index)
        if notify and self._on_select is not None:
            self._on_select(index, self._buttons[index].cget("text"))


class FilterBar(ctk.CTkFrame):
    """Groupe de pilules pour filtrer une liste, une seule active à la fois."""

    def __init__(
        self,
        master,
        filters: Sequence[str],
        on_change: Callable[[int], None] | None = None,
        active: int = 0,
        height: int = 36,
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", corner_radius=0, **kwargs)
        self._on_change = on_change
        self._buttons: list[PillButton] = []
        self._index = 0
        for index, label in enumerate(filters):
            button = PillButton(
                self,
                label,
                command=lambda i=index: self.select(i),
                width=124,
                height=height,
                font_size=theme.FONT_SMALL,
            )
            button.pack(side="left", padx=(0, theme.GAP - 4))
            self._buttons.append(button)
        if self._buttons:
            self.select(active, notify=False)

    @property
    def active(self) -> int:
        return self._index

    @property
    def filters(self) -> tuple[str, ...]:
        return tuple(button.cget("text") for button in self._buttons)

    def select(self, index: int, notify: bool = True) -> None:
        if not 0 <= index < len(self._buttons):
            return
        self._index = index
        for i, button in enumerate(self._buttons):
            button.set_selected(i == index)
        if notify and self._on_change is not None:
            self._on_change(index)


class ListPanel(ctk.CTkFrame):
    """Panneau arrondi contenant une liste défilante de lignes-pilules."""

    def __init__(
        self,
        master,
        on_select: Callable[[int], None] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE,
            corner_radius=theme.RADIUS_PANEL,
            **kwargs,
        )
        self._on_select = on_select
        self._rows: list[ListRow] = []
        self._count = 0
        self.selected: int | None = None

        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_fg_color=theme.SURFACE,
            scrollbar_button_color=theme.SURFACE_HOVER,
            scrollbar_button_hover_color=theme.BUTTON,
        )
        self._scroll.pack(fill="both", expand=True, padx=theme.PADDING, pady=theme.PADDING)
        self._scroll.grid_columnconfigure(0, weight=1)

    def set_items(self, labels: Sequence[str], select: int = 0) -> None:
        """Affiche `labels` en recyclant les lignes existantes.

        Reconstruire les boutons à chaque frappe coûtait plusieurs centaines de
        millisecondes : on garde donc une réserve de lignes et on ne fait que
        changer leur texte et leur visibilité.
        """
        while len(self._rows) < len(labels):
            index = len(self._rows)
            row = ListRow(self._scroll, "", command=lambda i=index: self.select(i))
            self._rows.append(row)

        for index, row in enumerate(self._rows):
            if index < len(labels):
                row.configure(text=labels[index])
                row.set_variant("button")
                row.grid(row=index, column=0, sticky="ew", pady=(0, theme.GAP - 4))
            else:
                row.grid_remove()

        self._count = len(labels)
        self.selected = None
        # Le recyclage change la hauteur du contenu : sans cette remise en haut,
        # la position de défilement de la liste précédente resterait appliquée
        # et la nouvelle liste apparaîtrait décalée vers le bas, voire vide.
        self.scroll_to_top()
        if self._count:
            self.select(min(max(select, 0), self._count - 1))

    def scroll_to_top(self) -> None:
        """Replace la liste au début (et recalcule la zone défilante)."""
        self._scroll._parent_canvas.yview_moveto(0.0)

    def select(self, index: int) -> None:
        if not 0 <= index < self._count:
            return
        self.selected = index
        for i in range(self._count):
            self._rows[i].set_selected(i == index)
        if self._on_select is not None:
            self._on_select(index)

    def see(self, index: int) -> None:
        """Fait défiler la liste pour rendre la ligne `index` visible."""
        if not 0 <= index < self._count:
            return
        self.update_idletasks()
        canvas = self._scroll._parent_canvas
        box = canvas.bbox("all")
        if not box:
            return
        height = box[3] - box[1]
        if height <= 0:
            return
        top = self._rows[index].winfo_y() - box[1]
        canvas.yview_moveto(max(0.0, min(1.0, top / height)))


class InfoPanel(ctk.CTkFrame):
    """Carte d'information : un titre centré puis une liste clé/valeur."""

    def __init__(self, master, title: str = "Info", **kwargs) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE,
            corner_radius=theme.RADIUS_PANEL,
            **kwargs,
        )
        self._title = ctk.CTkLabel(
            self,
            text=title,
            font=theme.font(theme.FONT_TITLE, "bold"),
            text_color=theme.ON_DARK,
        )
        self._title.pack(pady=(theme.GAP - 2, theme.GAP - 4))

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=theme.PADDING + 6, pady=(0, theme.GAP))
        self._body.grid_columnconfigure(0, weight=1)

    def set_title(self, text: str) -> None:
        self._title.configure(text=text)

    def set_fields(self, fields: Sequence[tuple[str, str]]) -> None:
        for child in self._body.winfo_children():
            child.destroy()
        for row, (key, value) in enumerate(fields):
            caption = ctk.CTkLabel(
                self._body,
                text=key.upper(),
                font=theme.font(theme.FONT_SMALL),
                text_color=theme.MUTED,
                anchor="w",
            )
            caption.grid(row=row * 2, column=0, sticky="w")
            content = ctk.CTkLabel(
                self._body,
                text=value,
                font=theme.font(theme.FONT_BODY, "bold"),
                text_color=theme.ACTIVE,
                anchor="w",
                justify="left",
                wraplength=260,
            )
            content.grid(row=row * 2 + 1, column=0, sticky="w", pady=(0, theme.GAP - 8))

    def set_message(self, message: str) -> None:
        for child in self._body.winfo_children():
            child.destroy()
        ctk.CTkLabel(
            self._body,
            text=message,
            font=theme.font(theme.FONT_BODY, "bold"),
            text_color=theme.ACTIVE,
            anchor="w",
            justify="left",
            wraplength=260,
        ).grid(row=0, column=0, sticky="w")


class ActionBar(ctk.CTkFrame):
    """Empilement vertical des boutons d'action."""

    def __init__(
        self,
        master,
        actions: Sequence[tuple[str, Callable[[], None]]],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.buttons: list[PillButton] = []
        for label, callback in actions:
            button = PillButton(self, label, command=callback, height=theme.ACTION_HEIGHT)
            button.pack(fill="x", pady=(0, theme.GAP - 2))
            self.buttons.append(button)

    def set_enabled(self, *states: bool) -> None:
        for button, state in zip(self.buttons, states):
            button.set_enabled(state)


class StatusBar(ctk.CTkLabel):
    """Ligne de statut discrète, sur le fond de la fenêtre."""

    def __init__(self, master, text: str = "") -> None:
        super().__init__(
            master,
            text=text,
            font=theme.font(theme.FONT_SMALL),
            text_color=theme.MUTED,
            anchor="w",
        )

    def set_status(self, text: str) -> None:
        self.configure(text=text)


class FormDialog(ctk.CTkToplevel):
    """Fenêtre modale réutilisable : formulaire de saisie ou confirmation.

    `on_submit` reçoit les valeurs (dans l'ordre des champs) et renvoie `None`
    en cas de succès, ou un message d'erreur à afficher sans fermer la fenêtre.
    `initial` permet de préremplir les champs. `select` remplace la saisie par
    une liste déroulante : `(libellé, ((texte affiché, valeur), ...))` et la
    valeur choisie est transmise seule. Sans champ (`fields=()` ni `select`),
    la fenêtre sert de confirmation : le texte `message` est alors affiché sous
    le titre.
    """

    def __init__(
        self,
        master,
        title: str,
        fields: Sequence[tuple[str, str]],
        on_submit: Callable[[list[str]], str | None],
        submit_label: str = "Ajouter",
        message: str = "",
        initial: Sequence[str] = (),
        select: tuple[str, Sequence[tuple[str, str]]] | None = None,
    ) -> None:
        super().__init__(master)
        self.withdraw()
        self.title(title)
        self.configure(fg_color=theme.BACKGROUND)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._on_submit = on_submit

        card = ctk.CTkFrame(
            self,
            fg_color=theme.SURFACE,
            corner_radius=theme.RADIUS_PANEL,
        )
        card.pack(fill="both", expand=True, padx=theme.GAP, pady=theme.GAP)

        ctk.CTkLabel(
            card,
            text=title,
            font=theme.font(theme.FONT_TITLE, "bold"),
            text_color=theme.ON_DARK,
        ).pack(pady=(theme.GAP, theme.GAP // 2))

        if message:
            ctk.CTkLabel(
                card,
                text=message,
                font=theme.font(theme.FONT_BODY),
                text_color=theme.ON_DARK,
                anchor="w",
                justify="left",
                wraplength=330 if fields or select else 290,
            ).pack(fill="x", padx=theme.GAP + 6, pady=(0, theme.GAP - 2))

        self._entries: list[SearchField] = []
        if fields:
            form = ctk.CTkFrame(card, fg_color="transparent")
            form.pack(fill="x", padx=theme.GAP + 6)
            for position, (label, placeholder) in enumerate(fields):
                ctk.CTkLabel(
                    form,
                    text=label.upper(),
                    font=theme.font(theme.FONT_SMALL),
                    text_color=theme.MUTED,
                    anchor="w",
                ).pack(fill="x")
                entry = SearchField(form, placeholder=placeholder, height=44, width=320)
                entry.pack(fill="x", pady=(2, theme.GAP - 4))
                if position < len(initial):
                    entry.insert(0, initial[position])
                self._entries.append(entry)

        self._select: ctk.CTkOptionMenu | None = None
        self._select_values: dict[str, str] = {}
        if select is not None:
            label, choices = select
            form = ctk.CTkFrame(card, fg_color="transparent")
            form.pack(fill="x", padx=theme.GAP + 6)
            ctk.CTkLabel(
                form,
                text=label.upper(),
                font=theme.font(theme.FONT_SMALL),
                text_color=theme.MUTED,
                anchor="w",
            ).pack(fill="x")
            displays = [display for display, _value in choices]
            self._select_values = dict(choices)
            wanted = initial[0] if initial else ""
            current = next(
                (display for display, value in choices if value == wanted),
                displays[0] if displays else "",
            )
            self._select = ctk.CTkOptionMenu(
                form,
                values=displays,
                width=360,
                height=44,
                corner_radius=theme.pill_radius(44),
                fg_color=theme.ON_DARK,
                button_color=theme.ON_DARK,
                button_hover_color=theme.SURFACE_HOVER,
                text_color=theme.ACTIVE,
                dropdown_fg_color=theme.ON_DARK,
                dropdown_hover_color=theme.SURFACE_HOVER,
                dropdown_text_color=theme.ACTIVE,
                font=theme.font(theme.FONT_BODY),
                dropdown_font=theme.font(theme.FONT_SMALL),
                dynamic_resizing=False,
                anchor="w",
            )
            self._select.set(current)
            self._select.pack(fill="x", pady=(2, theme.GAP - 4))

        self._error = ctk.CTkLabel(
            card,
            text="",
            font=theme.font(theme.FONT_SMALL, "bold"),
            text_color=theme.ACTIVE,
            anchor="w",
            justify="left",
            wraplength=330 if fields or select else 290,
        )
        self._error.pack(fill="x", padx=theme.GAP + 6)

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.pack(fill="x", padx=theme.GAP + 6, pady=(theme.GAP - 2, theme.GAP))
        PillButton(
            buttons,
            "Annuler",
            command=self.close,
            variant="hover",
            height=44,
            width=120,
            font_size=theme.FONT_LABEL,
        ).pack(side="left")
        PillButton(
            buttons,
            submit_label,
            command=self._submit,
            height=44,
            width=150,
            font_size=theme.FONT_LABEL,
        ).pack(side="right", padx=(theme.GAP + 6, 0))

        # Les événements clavier d'un champ remontent jusqu'à la fenêtre.
        self.bind("<Escape>", lambda _event: self.close())
        self.bind("<Return>", lambda _event: self._submit())

    def open(self) -> None:
        """Affiche la fenêtre, centrée sur sa fenêtre parente."""
        self.update_idletasks()
        self.deiconify()
        self.update_idletasks()

        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()
        parent = self.master
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        self.update()

        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.lift()
        if self._entries:
            self._entries[0].focus_set()
        elif self._select is not None:
            self._select.focus_set()
        else:
            self.focus_set()

    def close(self) -> None:
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    def _submit(self) -> None:
        if self._select is not None:
            values = [self._select_values.get(self._select.get(), "")]
        else:
            values = [entry.get().strip() for entry in self._entries]
        error = self._on_submit(values)
        if error:
            self._error.configure(text=error)
            return
        self.close()
