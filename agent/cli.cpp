#include <cstdio>
#include <filesystem>
#include <iostream>
#include <vector>

#include "cli.h"
#include "filemanager.h"
#include "library.h"

using namespace std;

namespace {

// Echappe une chaine pour qu'elle soit inseree telle quelle dans du JSON.
// L'UTF-8 est recopie octet par octet : les accents restent lisibles.
string jsonEscape(const string& value) {
    string out;
    out.reserve(value.size() + 2);
    for (unsigned char c : value) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c < 0x20) {
                    char buffer[8];
                    snprintf(buffer, sizeof(buffer), "\\u%04X", static_cast<unsigned int>(c));
                    out += buffer;
                } else {
                    out += static_cast<char>(c);
                }
                break;
        }
    }
    return out;
}

void printBooks(Library& library) {
    auto books = library.getAllBooks();
    cout << "\"books\":[";
    for (size_t i = 0; i < books.size(); ++i) {
        Book* book = books[i];
        if (i > 0) {
            cout << ',';
        }
        cout << "{\"title\":\"" << jsonEscape(book->getTitle())
             << "\",\"author\":\"" << jsonEscape(book->getAuthor())
             << "\",\"isbn\":\"" << jsonEscape(book->getISBN())
             << "\",\"available\":" << (book->getAvailability() ? "true" : "false")
             << ",\"borrowerId\":\"" << jsonEscape(book->getBorrowerId()) << "\"}";
    }
    cout << ']';
}

void printUsers(Library& library) {
    auto users = library.getAllUsers();
    cout << "\"users\":[";
    for (size_t i = 0; i < users.size(); ++i) {
        User* user = users[i];
        if (i > 0) {
            cout << ',';
        }
        cout << "{\"name\":\"" << jsonEscape(user->getName())
             << "\",\"userId\":\"" << jsonEscape(user->getUserId())
             << "\",\"borrowedIsbns\":[";
        auto borrowed = user->getBorrowedBooks();
        for (size_t j = 0; j < borrowed.size(); ++j) {
            if (j > 0) {
                cout << ',';
            }
            cout << '"' << jsonEscape(borrowed[j]) << '"';
        }
        cout << "]}";
    }
    cout << ']';
}

void printStats(Library& library) {
    cout << "\"stats\":{\"books\":" << library.getTotalBooks()
         << ",\"available\":" << library.getAvailableBookCount()
         << ",\"borrowed\":" << library.getCheckedOutBookCount()
         << ",\"users\":" << library.getAllUsers().size() << '}';
}

void printState(Library& library, const vector<string>* backup = nullptr) {
    cout << "{\"ok\":true,";
    printBooks(library);
    cout << ',';
    printUsers(library);
    cout << ',';
    printStats(library);
    if (backup != nullptr) {
        cout << ",\"backup\":[";
        for (size_t i = 0; i < backup->size(); ++i) {
            if (i > 0) {
                cout << ',';
            }
            cout << '"' << jsonEscape((*backup)[i]) << '"';
        }
        cout << ']';
    }
    cout << "}\n";
}

void printError(const string& message) {
    cout << "{\"ok\":false,\"error\":\"" << jsonEscape(message) << "\"}\n";
}

// Retire les espaces (et sauts de ligne) autour d'une saisie.
string trim(const string& value) {
    const string blanks = " \t\r\n";
    size_t start = value.find_first_not_of(blanks);
    if (start == string::npos) {
        return "";
    }
    size_t end = value.find_last_not_of(blanks);
    return value.substr(start, end - start + 1);
}

// Le stockage est en pipes et une ligne par enregistrement : ces caracteres
// casseraient le fichier si on les acceptait.
bool hasForbiddenCharacter(const string& value) {
    return value.find('|') != string::npos || value.find('\n') != string::npos ||
           value.find('\r') != string::npos;
}

}  // namespace

void printUsage(const char* programName) {
    cerr << "Usage: " << programName << " [--data-dir|-d <répertoire>]\n";
    cerr << "       " << programName << " -d <répertoire> --list\n";
    cerr << "       " << programName
         << " -d <répertoire> --add-book <titre> <auteur> <isbn>\n";
    cerr << "       " << programName
         << " -d <répertoire> --add-user <nom> <identifiant>\n";
    cerr << "       " << programName << " -d <répertoire> --remove-book <isbn>\n";
    cerr << "       " << programName << " -d <répertoire> --checkout <isbn> <identifiant>\n";
    cerr << "       " << programName << " -d <répertoire> --return <isbn>\n";
    cerr << "       " << programName << " -d <répertoire> --backup\n";
}

bool parseCliArguments(int argc, char* argv[], CliOptions& options, string& error) {
    auto setCommand = [&](const string& command) {
        if (!options.command.empty()) {
            error = "une seule commande est autorisée (" + options.command +
                    " et " + command + ").";
            return false;
        }
        options.command = command;
        return true;
    };

    for (int i = 1; i < argc; ++i) {
        string arg = argv[i];

        if (arg == "--data-dir" || arg == "-d") {
            if (i + 1 >= argc) {
                error = arg + " nécessite un répertoire.";
                return false;
            }
            options.dataDir = argv[++i];
        } else if (arg == "--help" || arg == "-h") {
            options.help = true;
        } else if (arg == "--list") {
            if (!setCommand("list")) {
                return false;
            }
        } else if (arg == "--backup") {
            if (!setCommand("backup")) {
                return false;
            }
        } else if (arg == "--add-book") {
            if (!setCommand("add-book")) {
                return false;
            }
            if (i + 3 >= argc) {
                error = arg + " nécessite un titre, un auteur et un ISBN.";
                return false;
            }
            options.title = argv[++i];
            options.author = argv[++i];
            options.isbn = argv[++i];
        } else if (arg == "--add-user") {
            if (!setCommand("add-user")) {
                return false;
            }
            if (i + 2 >= argc) {
                error = arg + " nécessite un nom et un identifiant.";
                return false;
            }
            options.name = argv[++i];
            options.userId = argv[++i];
        } else if (arg == "--remove-book") {
            if (!setCommand("remove-book")) {
                return false;
            }
            if (i + 1 >= argc) {
                error = arg + " nécessite un ISBN.";
                return false;
            }
            options.isbn = argv[++i];
        } else if (arg == "--checkout" || arg == "--return") {
            if (!setCommand(arg.substr(2))) {
                return false;
            }
            int needed = (options.command == "checkout") ? 2 : 1;
            if (i + needed >= argc) {
                error = arg + " nécessite " +
                        (needed == 2 ? "un ISBN et un identifiant utilisateur."
                                     : "un ISBN.");
                return false;
            }
            options.isbn = argv[++i];
            if (needed == 2) {
                options.userId = argv[++i];
            }
        } else {
            error = "argument inconnu '" + arg + "'.";
            return false;
        }
    }
    return true;
}

bool resolveDataFiles(const string& dataDir, string& booksFile, string& usersFile,
                      string& error) {
    if (dataDir.empty()) {
        booksFile.clear();
        usersFile.clear();
        return true;
    }
    if (!filesystem::is_directory(dataDir)) {
        error = "le répertoire " + dataDir + " n'existe pas.";
        return false;
    }
    booksFile = (filesystem::path(dataDir) / "books.txt").string();
    usersFile = (filesystem::path(dataDir) / "users.txt").string();
    return true;
}

int runCli(const CliOptions& options) {
    if (options.dataDir.empty()) {
        cerr << "Erreur : les commandes machine nécessitent --data-dir.\n";
        return 1;
    }

    string booksFile;
    string usersFile;
    string error;
    if (!resolveDataFiles(options.dataDir, booksFile, usersFile, error)) {
        cerr << "Erreur : " << error << "\n";
        return 1;
    }

    Library library;
    FileManager fileManager(booksFile, usersFile, false);
    fileManager.loadLibraryData(library);

    if (options.command == "list") {
        printState(library);
        return 0;
    }

    if (options.command == "backup") {
        if (!fileManager.fileExists(booksFile) && !fileManager.fileExists(usersFile)) {
            printError("aucun fichier de données à sauvegarder.");
            return 2;
        }
        vector<string> created;
        if (!fileManager.createBackup(&created)) {
            printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
            return 2;
        }
        printState(library, &created);
        return 0;
    }

    if (options.command == "add-book") {
        string title = trim(options.title);
        string author = trim(options.author);
        string isbn = trim(options.isbn);

        if (title.empty() || author.empty() || isbn.empty()) {
            printError("le titre, l'auteur et l'ISBN sont obligatoires.");
            return 2;
        }
        if (hasForbiddenCharacter(title) || hasForbiddenCharacter(author) ||
            hasForbiddenCharacter(isbn)) {
            printError("les champs ne peuvent pas contenir « | » ni de retour à la ligne.");
            return 2;
        }
        if (Book* existing = library.findBookByISBN(isbn)) {
            printError("un livre avec l'ISBN " + isbn + " existe déjà (« " +
                       existing->getTitle() + " »).");
            return 2;
        }

        library.addBook(Book(title, author, isbn));
        if (!fileManager.saveLibraryData(library)) {
            printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
            return 1;
        }

        printState(library);
        return 0;
    }

    if (options.command == "add-user") {
        string name = trim(options.name);
        string userId = trim(options.userId);

        if (name.empty() || userId.empty()) {
            printError("le nom et l'identifiant sont obligatoires.");
            return 2;
        }
        if (hasForbiddenCharacter(name) || hasForbiddenCharacter(userId)) {
            printError("les champs ne peuvent pas contenir « | » ni de retour à la ligne.");
            return 2;
        }
        if (User* existing = library.findUserById(userId)) {
            printError("un utilisateur avec l'identifiant " + userId + " existe déjà (« " +
                       existing->getName() + " »).");
            return 2;
        }

        library.addUser(User(name, userId));
        if (!fileManager.saveLibraryData(library)) {
            printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
            return 1;
        }

        printState(library);
        return 0;
    }

    if (options.command == "remove-book") {
        string isbn = trim(options.isbn);
        if (isbn.empty()) {
            printError("l'ISBN est obligatoire.");
            return 2;
        }
        Book* book = library.findBookByISBN(isbn);
        if (book == nullptr) {
            printError("aucun livre avec l'ISBN " + isbn + ".");
            return 2;
        }
        if (!book->getAvailability()) {
            string borrower = book->getBorrowerId();
            if (User* user = library.findUserById(borrower)) {
                borrower = user->getName();
            }
            printError("suppression impossible : « " + book->getTitle() +
                       " » est emprunté par " + borrower + ".");
            return 2;
        }

        library.removeBook(isbn);
        if (!fileManager.saveLibraryData(library)) {
            printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
            return 1;
        }

        printState(library);
        return 0;
    }

    if (options.command == "checkout") {
        string isbn = trim(options.isbn);
        string userId = trim(options.userId);
        if (isbn.empty() || userId.empty()) {
            printError("l'ISBN et l'identifiant sont obligatoires.");
            return 2;
        }
        Book* book = library.findBookByISBN(isbn);
        if (book == nullptr) {
            printError("aucun livre avec l'ISBN " + isbn + ".");
            return 2;
        }
        if (library.findUserById(userId) == nullptr) {
            printError("aucun utilisateur avec l'identifiant " + userId + ".");
            return 2;
        }
        if (!book->getAvailability()) {
            string borrower = book->getBorrowerId();
            if (User* user = library.findUserById(borrower)) {
                borrower = user->getName();
            }
            printError("emprunt impossible : « " + book->getTitle() +
                       " » est déjà emprunté par " + borrower + ".");
            return 2;
        }

        library.checkOutBook(isbn, userId);
        if (!fileManager.saveLibraryData(library)) {
            printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
            return 1;
        }

        printState(library);
        return 0;
    }

    if (options.command == "return") {
        string isbn = trim(options.isbn);
        if (isbn.empty()) {
            printError("l'ISBN est obligatoire.");
            return 2;
        }
        Book* book = library.findBookByISBN(isbn);
        if (book == nullptr) {
            printError("aucun livre avec l'ISBN " + isbn + ".");
            return 2;
        }
        if (book->getAvailability()) {
            printError("retour impossible : « " + book->getTitle() +
                       " » n'est pas emprunté.");
            return 2;
        }

        library.returnBook(isbn);
        if (!fileManager.saveLibraryData(library)) {
            printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
            return 1;
        }

        printState(library);
        return 0;
    }

    cerr << "Erreur : commande inconnue '" << options.command << "'.\n";
    return 1;
}
