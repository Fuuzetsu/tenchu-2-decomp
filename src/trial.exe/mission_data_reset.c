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
    for (row = 0; row < 32; row++)
        for (column = 0; column < 32; column++)
            TrialEditorMissionData.packed_map[row][column].object = 63;
    TrialEditorMissionData.unknown0274 = 3;
    ResetTrialMissionPlacements(1);
}
