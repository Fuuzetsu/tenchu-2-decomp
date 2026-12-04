#include "trial_editor.h"

void *memset(void *target, int value, unsigned int bytes);

void ResetTrialMissionData(void)
{
    TrialEditorMission *mission = &TrialEditorMissionData;
    int row, column, empty_record;

    memset(mission, 0, sizeof(*mission));
    empty_record = -1;
    for (row = 2; row >= 0; row--)
        mission->records[row].time_ticks = empty_record;
    for (row = 0; row < TRIAL_MAP_ROWS; row++)
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++)
            TrialEditorMissionData.packed_map[row][column].object = TRIAL_MAP_NO_OBJECT;
    TrialEditorMissionData.format_version = TRIAL_MISSION_FORMAT_VERSION;
    ResetTrialMissionPlacements(1);
}
