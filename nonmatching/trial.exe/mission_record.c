#include "trial_menu.h"
#include "save_state.h"

/* Keep the best three runs, preferring less effort when tenths are equal.
 * Names are filled by the subsequent name-entry page, not by this insertion.
 * Complete draft: retail 328 bytes, C 344; record-copy induction differs. */
void UpdateTrialMissionRecord(void)
{
    int i, j;

    TrialMenuRecordIndex = -1;
    if (MissionStats->outcome == 255)
        return;
    for (i = 0; i < 3; i++) {
        if (TrialMissionSettingsData.records[i].time_ticks >= 0) {
            if (TrialMissionSettingsData.records[i].time_ticks / 3 <
                MissionStats->elapsed_time / 3)
                continue;
            if (TrialMissionSettingsData.records[i].time_ticks / 3 ==
                    MissionStats->elapsed_time / 3 &&
                TrialMissionSettingsData.records[i].effort <= (short)MissionStats->effort)
                continue;
            for (j = 1; j >= i; j--)
                TrialMissionSettingsData.records[j + 1] = TrialMissionSettingsData.records[j];
        }
        TrialMissionSettingsData.records[i].time_ticks = MissionStats->elapsed_time;
        TrialMissionSettingsData.records[i].effort = MissionStats->effort;
        TrialMissionSettingsData.records[i].character = SaveState->selected_character;
        TrialMissionSettingsData.records[i].stealth_kills = MissionStats->stealth_kills;
        TrialMenuRecordIndex = i;
        return;
    }
}
