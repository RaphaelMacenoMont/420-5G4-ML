# AGENTS.md — agent/

C++17/CMake console app plus a Python/customtkinter UI in `ui/`. The rest of the
repo (`apprentissage/`, `analyseimage/`) is separate Python/ML coursework — only
touch `agent/` unless asked.

## Build & run

```bash
cd agent
cmake -S . -B build
cmake --build build -j
./build/bibliotheque -d data
```

- Binary is `bibliotheque`.
- `CMakeLists.txt` globs `*.cpp`: after adding/removing a source, re-run the
  `cmake -S . -B build` configure step. A plain rebuild will not pick it up.
- `-d/--data-dir` is required for persistence. Without it both data filenames are
  `""`, so loading silently does nothing and saving fails. Run from `agent/` so
  `-d data` resolves.
- No tests, linter, or formatter. Verification = a clean build; warnings are on
  (`-Wall -Wextra -Wpedantic`, C++17, no extensions).
- Menu is interactive stdin. Smoke-test with piped input, e.g.
  `printf '0\n' | ./build/bibliotheque -d data`.
- Machine mode used by the Python UI: `--list`, `--add-book <titre> <auteur>
  <isbn>`, `--add-user <nom> <id>`, `--remove-book <isbn>`,
  `--checkout <isbn> <id>`, `--return <isbn>` and `--backup` print one line of
  JSON on stdout. `--list` is read-only, `--backup` only copies the data files
  to `*.txt.backup`; the others save the data files. Errors go to stderr and
  the exit code is `2` when the operation is refused.

## Layout

- `main.cpp` — menu loop (French text); argument parsing lives in `cli.*`.
- `cli.*` — `-d/--data-dir` parsing, `--help`, and the JSON machine commands.
- `library.*` — in-memory store (`unique_ptr<Book/User>`), search, loan, stats.
- `filemanager.*` — pipe-separated persistence plus `.backup` copies. The
  third constructor argument (`verbose`) silences its messages for JSON output.
- `book.*`, `user.*` — models and their (de)serialization.
- `data/` — sample fixtures (41 books, 25 users) used with `-d data`.

## Data format (when editing fixtures directly)

- `books.txt`: `title|author|isbn|available|borrowerId` (`1`/`0`; borrowerId
  empty when available).
- `users.txt`: `name|userId|isbn1,isbn2,...`.
- Keep them consistent: a checked-out book's `borrowerId` must match a user
  whose borrowed list contains that ISBN.

## Python UI (`ui/`)

Customtkinter window that displays the books and users by calling the C++
binary (`backend.py` wraps `--list` and `--add-book`). It never reads or writes
the `.txt` files itself. `customtkinter` is not installed system-wide; use the
project venv.

```bash
cd agent/ui
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py                  # -d ../data --binary ../build/bibliotheque
```

- Entry point `app.py`, window class in `main_window.py`, data access in
  `backend.py`, reusable widgets in `components.py`/`theme.py`.
- Needs X11 (`DISPLAY` + mounted X socket, provided by the devcontainer).
- Book and user creation, book deletion, borrowing and returning are wired
  (`components.FormDialog` → `backend.add_book` / `backend.add_user` /
  `backend.remove_book` / `backend.checkout` / `backend.return_book`); the loan
  dialog picks the user from a dropdown of `Nom (identifiant)`.
- « Sauvegarder » in the header calls `backend.backup()` (`--backup`), which
  copies `books.txt`/`users.txt` to `*.backup` next to them.
- The Livre tab has a `components.FilterBar` (Tous / Disponibles / Empruntés)
  combined with the search; it stays active across tabs and the list selection
  moves to the neighbour when an action removes the current book from the filter.
- Headless-safe smoke test: `MainWindow(LibraryBackend(...))`,
  `app.after(500, app.destroy)`, `app.mainloop()`.
- `test_interface.py` is the standalone component gallery on fake data; it does
  not touch the backend.

## Gotchas

- Root `.vscode/settings.json` hardcodes `/home/raphael/...`; don't rely on it.
- Git commit messages are French with a bracketed tag prefix (`[CREATE]`,
  `[REMISE]`).
