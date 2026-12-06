#include "mission_scenario.h"

void UpdateMissionScenario(short updating)
{
    switch (CurrentMap) {
    case GAME_MAP_TRAINING_VILLAGE:
        UpdateMissionTraining(updating);
        break;
    case GAME_MAP_SHADOW_PURSUIT:
    case GAME_MAP_SEA_BATTLE:
    case GAME_MAP_FINAL_DAWN:
        SpawnMissionArrow(updating);
        break;
    }
}
