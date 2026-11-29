#include <cstdio>
#include <filesystem>
#include <iostream>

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

void printState(Library& library) {
    cout << "{\"ok\":true,";
    printBooks(library);
    cout << ',';
    printUsers(library);
    cout << ',';
    printStats(library);
    cout << "}\n";
}

void printError(const string& message) {
    cout << "{\"ok\":false,\"error\":\"" << jsonEscape(message) << "\"}\n";
}

}  // namespace

void printUsage(const char* programName) {
    cerr << "Usage: " << programName << " [--data-dir|-d <répertoire>]\n";
    cerr << "       " << programName << " -d <répertoire> --list\n";
    cerr << "       " << programName << " -d <répertoire> --checkout <isbn> <identifiant>\n";
    cerr << "       " << programName << " -d <répertoire> --return <isbn>\n";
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

    bool ok = false;
    string message;
    if (options.command == "checkout") {
        ok = library.checkOutBook(options.isbn, options.userId);
        if (!ok) {
            message = "emprunt impossible : vérifiez l'ISBN, l'identifiant et la disponibilité.";
        }
    } else if (options.command == "return") {
        ok = library.returnBook(options.isbn);
        if (!ok) {
            message = "retour impossible : vérifiez l'ISBN et que le livre est emprunté.";
        }
    } else {
        cerr << "Erreur : commande inconnue '" << options.command << "'.\n";
        return 1;
    }

    if (!ok) {
        printError(message);
        return 2;
    }

    if (!fileManager.saveLibraryData(library)) {
        printError("sauvegarde impossible : vérifiez les droits sur le répertoire de données.");
        return 1;
    }

    printState(library);
    return 0;
}
