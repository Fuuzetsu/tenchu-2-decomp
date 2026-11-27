#include "save_state.h"

unsigned int CalculateSaveChecksum(const GameSaveState *save)
{
    unsigned int checksum = 128;
    const unsigned int *word = (const unsigned int *)save;
    int i;

    /* Only the first 24 bytes and the retained mission statistics participate.
     * The original does not checksum the whole save state. */
    i = 5;
    do {
        i--;
        checksum += *word++;
    } while (i >= 0);
    word = (const unsigned int *)&save->mission_statistics;
    i = 3;
    do {
        i--;
        checksum += *word++;
    } while (i >= 0);
    return checksum;
}
