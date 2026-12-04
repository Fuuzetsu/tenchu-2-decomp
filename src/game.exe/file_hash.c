#include "file.h"

unsigned int strlen(const char *string);
int toupper(int character);

enum { FILE_HASH_CHARACTER_BITS = 8, FILE_HASH_LANES = 4 };

unsigned int HashFileName(char *name)
{
    int index = 0;
    int length = strlen(name);
    unsigned int hash = 0;
    int bit;
    int character;

    for (; index < length; index++)
    {
        /* Keep the signed input char passed to toupper and narrow its result.
         * Contributions repeat every four characters and add with carries. */
        character = (unsigned char)toupper(name[index]);
        for (bit = 0; bit < FILE_HASH_CHARACTER_BITS; bit++)
            hash += ((character >> bit) & 1) << (bit * FILE_HASH_LANES + index % FILE_HASH_LANES);
    }
    return hash;
}
