#include "save_state.h"

unsigned int CalculateSaveChecksum(const GameSaveState *save)
{
    unsigned int checksum = 128;
    const unsigned int *word = (const unsigned int *)save;
    int i;

    /* Only the first 24 bytes and the 16-byte range at 0x7e0 participate.
     * The original does not checksum the whole save state. */
    i = 5;
    do {
        i--;
        checksum += *word++;
    } while (i >= 0);
    word = (const unsigned int *)((const char *)save + 0x7e0);
    i = 3;
    do {
        i--;
        checksum += *word++;
    } while (i >= 0);
    return checksum;
}
