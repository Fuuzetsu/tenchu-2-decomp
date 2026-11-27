#ifndef TENCHU2_MISSION_SCENARIO_H
#define TENCHU2_MISSION_SCENARIO_H

#include "mission.h"

typedef struct EquipmentCell {
    short x, y;
    short up, down, left, right;
    short item, name;
} EquipmentCell;

typedef struct EquipmentSlot {
    short item, count;
} EquipmentSlot;

extern char MissionAttackTablePath[];
extern POLY_FT4 EquipmentDescriptionQuad;
extern char EquipmentImageArchivePath[];
extern EquipmentCell EquipmentCells[19];
extern const unsigned char *EquipmentDescriptions[22];
extern short EquipmentUnlockCommand[17], EquipmentRefillCommand[7];

void PrepareEquipmentDescription(const unsigned char *text, short line);
void DrawEquipmentDescription(short x, short y);
void UpdateMissionTraining(short updating);
void SpawnMissionArrow(short updating);

#endif
