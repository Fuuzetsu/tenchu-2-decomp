#include "trial_menu.h"
#include "save_state.h"

/* Keep the best three runs, preferring less effort when tenths are equal.
 * Names are filled by the subsequent name-entry page, not by this insertion.
 * Complete 328-byte draft; copy addresses, registers and scheduling still differ. */
void UpdateTrialMissionRecord(void)
{
    int i, j;
    TrialEditorMissionRecord *shift;

    TrialMenuRecordIndex = -1;
    if (MissionStats->outcome == TRIAL_MISSION_RECORD_DISABLED)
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
            /* Move occupied records toward the tail before filling this slot. */
            for (j = 1, shift = &TrialMissionSettingsData.records[j];
                 j >= i; j--, shift--)
                shift[1] = shift[0];
        }
        TrialMissionSettingsData.records[i].time_ticks = MissionStats->elapsed_time;
        TrialMissionSettingsData.records[i].effort = MissionStats->effort;
        TrialMissionSettingsData.records[i].character = SaveState->selected_character;
        TrialMissionSettingsData.records[i].stealth_kills = MissionStats->stealth_kills;
        TrialMenuRecordIndex = i;
        return;
    }
}
