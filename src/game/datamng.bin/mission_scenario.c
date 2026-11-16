#include "mission_scenario.h"

void UpdateMissionScenario(short updating)
{
    switch (CurrentMap) {
    case 0:
        UpdateMissionTraining(updating);
        break;
    case 6:
    case 21:
    case 23:
        SpawnMissionArrow(updating);
        break;
    }
}
