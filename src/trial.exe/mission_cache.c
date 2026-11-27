#include "trial_menu.h"

char *strncpy(char *destination, const char *source, unsigned int count);

/* Copy the entire 128-byte menu slice, including its retained unknown bytes. */
static inline void CopyMissionSettings(TrialMenuMissionSettings *destination,
                                      TrialEditorMission *mission)
{
    *destination = *(TrialMenuMissionSettings *)&mission->header.file_id;
}

void UpdateTrialMissionCache(int operation, short port, short index)
{
    int i, list;

    if (operation == TRIAL_CACHE_REMOVE) {
        /* Compact every trailing slot, including unused entries. */
        for (i = index; i < 14; i++) {
            TrialMenuMissionLists[port + 2][i] = TrialMenuMissionLists[port + 2][i + 1];
            strncpy(TrialMenuCardFileNames[port][i], TrialMenuCardFileNames[port][i + 1], 24);
        }
        list = port + 2;
        TrialMenuMissionCounts[list]--;
        MenuCardDirectoryCounts[port]--;
        MenuCardBlocksUsed[port]--;
    } else if (operation == TRIAL_CACHE_PUBLISH) {
        if (port < 0) {
            CopyMissionSettings(TrialMenuSelectedSettings, &TrialEditorMissionData);
        } else {
            CopyMissionSettings(&TrialMenuMissionLists[port + 2][index],
                                &TrialEditorMissionData);
        }
    }
}
