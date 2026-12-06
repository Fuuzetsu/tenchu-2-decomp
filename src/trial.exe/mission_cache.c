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
        for (i = index; i < MENU_CARD_DIRECTORY_ENTRIES - 1; i++) {
            TrialMenuMissionLists[port + TRIAL_LIST_CARD_1][i] =
                TrialMenuMissionLists[port + TRIAL_LIST_CARD_1][i + 1];
            strncpy(TrialMenuCardFileNames[port][i],
                    TrialMenuCardFileNames[port][i + 1],
                    sizeof(TrialMenuCardFileNames[0][0]));
        }
        list = port + TRIAL_LIST_CARD_1;
        TrialMenuMissionCounts[list]--;
        MenuCardDirectoryCounts[port]--;
        MenuCardBlocksUsed[port]--;
    } else if (operation == TRIAL_CACHE_PUBLISH) {
        if (port < 0) {
            CopyMissionSettings(TrialMenuSelectedSettings, &TrialEditorMissionData);
        } else {
            CopyMissionSettings(&TrialMenuMissionLists[port + TRIAL_LIST_CARD_1][index],
                                &TrialEditorMissionData);
        }
    }
}
