#ifndef FILEMANAGER_H
#define FILEMANAGER_H

#include <string>
#include <vector>

#include "library.h"

using namespace std;

class FileManager {
private:
    string booksFileName;
    string usersFileName;
    bool verbose;  // false en mode machine : la sortie doit rester du JSON

public:
    // Constructor
    FileManager(const string& booksFile, const string& usersFile, bool verbose = true);
    
    // File operations
    bool saveLibraryData(Library& library);
    bool loadLibraryData(Library& library);
    
    // Individual file operations
    bool saveBooksToFile(Library& library);
    bool saveUsersToFile(Library& library);
    bool loadBooksFromFile(Library& library);
    bool loadUsersFromFile(Library& library);
    
    // Utility methods
    bool fileExists(const string& filename);

    // Copie books.txt et users.txt vers *.backup (ecrase l'ancienne copie).
    // Renseigne `created` avec les chemins des copies realisees, si fourni.
    // Retourne false si aucun fichier source n'existe ou si une copie echoue.
    bool createBackup(std::vector<std::string>* created = nullptr);
};

#endif
