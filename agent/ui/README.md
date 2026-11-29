# Interface graphique (customtkinter)

Fenêtre minimale de l'application de gestion de bibliothèque.

## Installation

```bash
cd agent/ui
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Lancement

```bash
cd agent/ui
source .venv/bin/activate
python app.py
```

## Interface de test (maquette)

`test_interface.py` assemble les briques de `theme.py` et `components.py` en
suivant `MaquetteUI.png`. Il travaille sur des données factices en mémoire :
aucune lecture ni écriture sur le disque, aucun lien avec le binaire C++.

```bash
cd agent/ui
source .venv/bin/activate
python test_interface.py
```

- Vue « Écran » : onglets Livre / Utilisateur / Autre, recherche, liste,
  panneau d'info et boutons Emprunter / Retourner / Supprimer.
- Vue « Galerie de composants » (bouton en bas à droite) : chaque composant
  présenté dans tous ses états, plus la palette.

`app.py` reste la fenêtre principale tant que l'interface n'est pas câblée au
backend.

## Affichage (X11)

Le devcontainer monte le socket X11 et transmet `DISPLAY`. Si la fenêtre ne
s'affiche pas (`couldn't connect to display`), vérifier que `DISPLAY` est défini
et que le serveur X de l'hôte autorise la connexion (`xhost +local:`).
