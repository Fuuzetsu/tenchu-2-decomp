#include "trial_menu.h"

void *memset(void *destination, int value, unsigned int count);
char *strncpy(char *destination, const char *source, unsigned int count);

void CopyTrialMissionCardTitle(TrialEditorMission *mission)
{
    char title[68];

    memset(title, 0, sizeof(title));
    /* The original 64-byte read starts at the 32-byte mission title. Without
     * a zero it also copies author/password bytes and part of the first record. */
    strncpy(title, (char *)mission + 0x20c, 64);
    strncpy(mission->header.card.title, title, 64);
}
