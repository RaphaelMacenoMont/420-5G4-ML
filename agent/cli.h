#ifndef CLI_H
#define CLI_H

#include <string>

// Options lues sur la ligne de commande.
// command vide = menu interactif ; sinon "list", "backup", "add-book",
// "add-user", "remove-book", "checkout" ou "return".
struct CliOptions {
    std::string dataDir;
    std::string command;
    std::string title;
    std::string author;
    std::string isbn;
    std::string name;
    std::string userId;
    bool help = false;
};

void printUsage(const char* programName);

// Lit argv et remplit options. Retourne false et renseigne error si un
// argument est inconnu ou incomplet.
bool parseCliArguments(int argc, char* argv[], CliOptions& options, std::string& error);

// Construit les chemins books.txt / users.txt a partir du repertoire.
// Un dataDir vide laisse les deux chemins vides (aucune persistance).
bool resolveDataFiles(const std::string& dataDir, std::string& booksFile,
                      std::string& usersFile, std::string& error);

// Execute une commande machine et retourne le code de sortie du programme.
int runCli(const CliOptions& options);

#endif
