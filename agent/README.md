# Construire le projet
Vous pouvez utiliser un dev container de base C++ de VScode.
Le projet utilise cmake, pensez à l'inclure dans votre dev container.

Voici les lignes de commandes pour compiler le projet:
```
$ mkdir build
$ cd build
$ cmake ..
$ make
```

# Répertoire data

Il contient 2 fichiers `books.txt`et `users.txt` que vous pouvez utilisez pour tester votre code.
Pour ca il suffit de donner chemin vers le repertoire data avec l'application `bibliotheque -d <chemin verrs data>`

# Mode machine (interface graphique)

Le binaire peut aussi renvoyer son état en JSON, sans passer par le menu :

```bash
./build/bibliotheque -d data --list
./build/bibliotheque -d data --add-book <titre> <auteur> <isbn>
./build/bibliotheque -d data --add-user <nom> <identifiant>
./build/bibliotheque -d data --remove-book <isbn>
./build/bibliotheque -d data --checkout <isbn> <identifiant>
./build/bibliotheque -d data --return <isbn>
./build/bibliotheque -d data --backup
```

`--list` ne modifie rien et `--backup` ne fait que copier les fichiers de
données vers `books.txt.backup` et `users.txt.backup` (sans les modifier).
`--add-book`, `--add-user`, `--remove-book`, `--checkout` et `--return`
appliquent la règle métier correspondante, sauvegardent les fichiers puis
renvoient l'état à jour. Un livre ajouté est toujours disponible, un
utilisateur ajouté n'a aucun emprunt, et un livre emprunté ne peut pas être
supprimé. Un emprunt est refusé si l'ISBN ou l'utilisateur est inconnu, ou si
le livre est déjà emprunté (le message nomme alors l'emprunteur) ; un retour
est refusé si le livre est inconnu ou n'est pas emprunté. Une sauvegarde
échoue si aucun fichier de données n'existe ou si la copie est impossible.
Le JSON est écrit sur stdout, les erreurs sur stderr, et le code de sortie
vaut `2` si l'opération est refusée. L'interface de `ui/` utilise ce mode
comme backend.

### Readme Projet