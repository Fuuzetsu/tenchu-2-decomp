#include "trial_menu.h"
#include "save_state.h"

static inline GameSaveState *GetTrialSavedGame(void)
{
    return SaveState;
}

/* Keep the best three runs, preferring less effort when tenths are equal.
 * Names are filled by the subsequent name-entry page, not by this insertion. */
void UpdateTrialMissionRecord(void)
{
    int i, j;
    TrialMenuMissionSettings *shift;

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
            /* Move records backward using their stride within the settings.
             * The shifted base retains the record member's offset. */
            for (j = 1; j >= i; j--) {
                shift = (TrialMenuMissionSettings *)
                    ((unsigned char *)&TrialMissionSettingsData +
                     j * sizeof(TrialEditorMissionRecord));
                shift->records[1] = shift->records[0];
            }
        }
        TrialMissionSettingsData.records[i].time_ticks = MissionStats->elapsed_time;
        TrialMissionSettingsData.records[i].effort = MissionStats->effort;
        TrialMissionSettingsData.records[i].character = GetTrialSavedGame()->selected_character;
        TrialMissionSettingsData.records[i].stealth_kills = MissionStats->stealth_kills;
        TrialMenuRecordIndex = i;
        return;
    }
}
