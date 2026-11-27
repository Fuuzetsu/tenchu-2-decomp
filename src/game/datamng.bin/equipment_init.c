#include "mission_scenario.h"
#include "file.h"

/* Filled from the mission's attack table when this module is initialized. */
AttackDefinition *AttackDefinitions = 0;

void InitMissionEquipment(void)
{
    AttackDefinitions = LoadFile(MissionAttackTablePath);
}
