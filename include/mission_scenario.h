#ifndef TENCHU2_MISSION_SCENARIO_H
#define TENCHU2_MISSION_SCENARIO_H

#include "mission.h"

extern char MissionAttackTablePath[];
extern POLY_FT4 EquipmentDescriptionQuad;

void PrepareEquipmentDescription(unsigned char *text, short line);
void DrawEquipmentDescription(short x, short y);
void UpdateMissionTraining(short updating);
void SpawnMissionArrow(short updating);

#endif
