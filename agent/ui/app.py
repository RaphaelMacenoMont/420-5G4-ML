import argparse
from pathlib import Path

import customtkinter as ctk

from backend import DEFAULT_BINARY, DEFAULT_DATA_DIR, LibraryBackend
from main_window import MainWindow


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Interface graphique de gestion de bibliothèque."
    )
    parser.add_argument(
        "-d",
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="répertoire contenant books.txt et users.txt (défaut : agent/data)",
    )
    parser.add_argument(
        "--binary",
        type=Path,
        default=DEFAULT_BINARY,
        help="binaire C++ interrogé (défaut : agent/build/bibliotheque)",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    ctk.set_appearance_mode("light")

    backend = LibraryBackend(args.data_dir.resolve(), args.binary.resolve())
    app = MainWindow(backend)
    app.mainloop()


if __name__ == "__main__":
    main()
