"""Palette et réglages visuels, relevés sur MaquetteUI.png.

Design plat à cinq couleurs : un fond vert clair, des panneaux vert moyen, des
boutons vert foncé et un état sélectionné quasi noir.
"""

import customtkinter as ctk

# --- Palette ---------------------------------------------------------------

BACKGROUND = "#D4FFBA"      # fond général
SURFACE = "#89D6A2"         # barre du haut, panneaux, onglets inactifs
BUTTON = "#538663"          # boutons d'action, lignes inactives
ACTIVE = "#111D15"          # élément sélectionné
ON_DARK = "#FFFEFE"         # texte et champ de recherche

SURFACE_HOVER = "#7ECB97"
BUTTON_HOVER = "#477455"
ACTIVE_HOVER = "#1C2B21"
MUTED = "#3F6B4F"           # texte secondaire sur le fond
DISABLED_TEXT = "#9FC9AE"

# --- Typographie et dimensions --------------------------------------------

FONT_FAMILY = "DejaVu Sans"
FONT_SMALL = 13
FONT_BODY = 15
FONT_LABEL = 18
FONT_TITLE = 24

PADDING = 20
GAP = 14
RADIUS_PANEL = 26
TOPBAR_HEIGHT = 76
PILL_HEIGHT = 50
ROW_HEIGHT = 54
ACTION_HEIGHT = 54

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 820
WINDOW_MIN_WIDTH = 960
WINDOW_MIN_HEIGHT = 640


def font(size: int = FONT_BODY, weight: str = "normal") -> ctk.CTkFont:
    """Police du thème, sans dépendre d'une police système particulière."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def pill_radius(height: int) -> int:
    """Rayon nécessaire pour obtenir une pilule sur un widget de `height` px."""
    return height // 2


def apply(window: ctk.CTk) -> None:
    """Applique le fond et la taille minimale à la fenêtre."""
    window.configure(fg_color=BACKGROUND)
    window.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)


def center(window: ctk.CTk, width: int = WINDOW_WIDTH, height: int = WINDOW_HEIGHT) -> None:
    """Centre la fenêtre sur l'écran, sans dépasser la taille disponible."""
    width = min(width, max(window.winfo_screenwidth() - 80, WINDOW_MIN_WIDTH))
    height = min(height, max(window.winfo_screenheight() - 90, WINDOW_MIN_HEIGHT))
    x = max((window.winfo_screenwidth() - width) // 2, 0)
    y = max((window.winfo_screenheight() - height) // 2, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")
