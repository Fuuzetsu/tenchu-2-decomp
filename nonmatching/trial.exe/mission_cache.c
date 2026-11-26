#include "trial_menu.h"

char *strncpy(char *destination, const char *source, unsigned int count);

void UpdateTrialMissionCache(int operation, short port, short index)
{
    int i, list;
    TrialEditorMission *mission;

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
            TrialMenuMissionSettings *destination = TrialMenuSelectedSettings;
            mission = &TrialEditorMissionData;
            *destination = *(TrialMenuMissionSettings *)
                ((char *)mission + 0x200);
        } else {
            mission = &TrialEditorMissionData;
            TrialMenuMissionLists[port + 2][index] = *(TrialMenuMissionSettings *)
                ((char *)mission + 0x200);
        }
    }
}
