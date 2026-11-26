#include "trial_menu.h"

/* The file stores a sample checksum, not a sum of the complete 8 KiB block.
 * Include 68 metadata bytes and the first 32 bytes of placements 0 and 19. */
unsigned int CalculateTrialMissionChecksum(const TrialEditorMission *mission)
{
    unsigned int sum = 64;
    const unsigned int *words;
    int i;

    words = (const unsigned int *)((const char *)mission + 0x200);
    for (i = 16; i >= 0;) {
        i--;
        sum += *words++;
    }
    words = (const unsigned int *)&mission->placements[0];
    for (i = 7; i >= 0;) {
        i--;
        sum += *words++;
    }
    words = (const unsigned int *)&mission->placements[19];
    for (i = 7; i >= 0;) {
        i--;
        sum += *words++;
    }
    return sum;
}
