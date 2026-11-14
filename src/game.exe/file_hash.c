#include "file.h"

unsigned int strlen(const char *string);
int toupper(int character);

unsigned int HashFileName(char *name)
{
    int index = 0;
    int length = strlen(name);
    unsigned int hash = 0;
    int bit;
    int character;

    for (; index < length; index++)
    {
        character = (unsigned char)toupper(name[index]);
        for (bit = 0; bit < 8; bit++)
            hash += ((character >> bit) & 1) << (bit * 4 + index % 4);
    }
    return hash;
}
