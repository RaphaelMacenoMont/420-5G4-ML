# Interface graphique (customtkinter)

Fenêtre de l'application de gestion de bibliothèque. Elle affiche les livres et
les utilisateurs du projet C++ en interrogeant le binaire `bibliotheque` en mode
machine : aucun accès direct aux fichiers `.txt`.

## Installation

```bash
cd agent/ui
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Lancement

Compiler d'abord le projet C++ (voir `agent/README.md`) :

```bash
cd agent
cmake -S . -B build
cmake --build build -j
```

Puis lancer l'interface :

```bash
cd agent/ui
source .venv/bin/activate
python app.py
```

Options :

- `-d/--data-dir` : répertoire contenant `books.txt` et `users.txt`
  (défaut : `agent/data`).
- `--binary` : binaire C++ interrogé (défaut : `agent/build/bibliotheque`).

## État actuel

Onglets Livre et Utilisateur, recherche (titre, auteur, ISBN, nom, identifiant),
panneaux d'info, compteurs, bouton « Rafraîchir » et bouton « Sauvegarder »
dans la barre du haut.

« Sauvegarder » appelle `--backup` : les fichiers de données sont copiés vers
`books.txt.backup` et `users.txt.backup` dans le répertoire `-d`, comme
l'option 13 du menu. Une sauvegarde existante est remplacée, sans confirmation
ni modification des données elles-mêmes ; le statut indique le résultat.

L'onglet Livre ajoute un filtre d'état au-dessus de la liste : « Tous »,
« Disponibles » ou « Empruntés ». Le filtre se cumule avec la recherche, reste
actif quand on passe sur l'onglet Utilisateur, et la barre de statut annonce
alors le nombre de résultats sur le total. Si une action fait sortir le livre du
filtre courant (emprunt sous « Disponibles », retour sous « Empruntés »), la
liste se met à jour et la sélection glisse sur le livre voisin.

L'onglet Livre propose « Ajouter un livre » : un dialogue demande titre, auteur
et ISBN, puis appelle `bibliotheque -d <dir> --add-book`. Un ISBN déjà présent
ou un champ vide est refusé, avec le message du binaire affiché dans le
dialogue. Le nouveau livre apparaît dans la liste et est sélectionné.

De même, l'onglet Utilisateur propose « Ajouter un utilisateur » (nom et
identifiant, via `--add-user`). Un identifiant déjà présent est refusé ; le
nouvel utilisateur, sans emprunt, apparaît dans la liste et est sélectionné.

Sur l'onglet Livre, le bouton « Supprimer » demande confirmation puis appelle
`--remove-book`. Un livre emprunté est refusé, avec le message du binaire
affiché dans le dialogue ; sinon le livre disparaît de la liste et le statut
indique sa suppression.

Le bouton « Emprunter » s'active pour un livre disponible sélectionné (et au
moins un utilisateur enregistré). Le dialogue rappelle le livre et propose une
liste déroulante des utilisateurs, libellés « Nom (identifiant) » et triés par
nom, présélectionnée sur le dernier utilisateur consulté dans l'onglet
Utilisateur. Il appelle `--checkout` : un livre déjà emprunté est refusé avec le
message du binaire, sinon le panneau d'info passe à « Emprunté par … » et le
statut indique l'emprunt.

Le bouton « Retourner » s'active pour un livre emprunté sélectionné. Après
confirmation (titre et emprunteur rappelés), il appelle `--return` : le livre
redevient disponible, le panneau d'info l'indique et le statut annonce le
retour. Un livre déjà disponible ou inconnu est refusé avec le message du
binaire.

L'interface n'appelle que le binaire (`--list`, `--add-book`, `--add-user`,
`--remove-book`, `--checkout`, `--return`, `--backup`), qui renvoie du JSON.
Les règles métier et le format de stockage restent donc uniquement côté C++.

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

## Affichage (X11)

Le devcontainer monte le socket X11 et transmet `DISPLAY`. Si la fenêtre ne
s'affiche pas (`couldn't connect to display`), vérifier que `DISPLAY` est défini
et que le serveur X de l'hôte autorise la connexion (`xhost +local:`).

### Readme UI