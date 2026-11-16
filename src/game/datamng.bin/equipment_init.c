#include "mission_scenario.h"
#include "file.h"

void InitMissionEquipment(void)
{
    AttackDefinitions = LoadFile(MissionAttackTablePath);
}
