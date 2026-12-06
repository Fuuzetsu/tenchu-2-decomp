#ifndef TENCHU2_MISSION_SCENARIO_H
#define TENCHU2_MISSION_SCENARIO_H

#include "mission.h"

enum {
    EQUIPMENT_CELL_COUNT = 19,
    EQUIPMENT_SLOT_COUNT = 6,
    EQUIPMENT_CARRY_LIMIT = 12,
    EQUIPMENT_GRAND_MASTER_CARRY_LIMIT = 24,
    EQUIPMENT_RING_COUNT = 3,
    EQUIPMENT_NAME_ROWS = 10,
    EQUIPMENT_HISTORY_CAPACITY = 32,
    EQUIPMENT_HISTORY_COUNT = 26,
    EQUIPMENT_UNLOCK_COMMAND_COUNT = 17,
    EQUIPMENT_REFILL_COMMAND_COUNT = 7,
    EQUIPMENT_FADE_LIMIT = 240,
    EQUIPMENT_FADE_STEP = 8,
    EQUIPMENT_ICON_SELECTED = 240,
    EQUIPMENT_ICON_UNSELECTED = 96,
    EQUIPMENT_DESCRIPTION_GLYPH_ROWS = 15
};

/* Negative values are transient feedback/cache markers, never table indices. */
enum EquipmentDescriptionKind {
    EQUIPMENT_DESCRIPTION_OUT_OF_STOCK = -2,
    EQUIPMENT_DESCRIPTION_NONE = -1,
    EQUIPMENT_DESCRIPTION_ITEM_LIMIT = 0,
    EQUIPMENT_DESCRIPTION_SLOT_LIMIT = 1,
    EQUIPMENT_DESCRIPTION_CAPACITY_LIMIT = 2,
    EQUIPMENT_DESCRIPTION_ITEM_BASE = 3,
    EQUIPMENT_DESCRIPTION_COUNT = EQUIPMENT_DESCRIPTION_ITEM_BASE + EQUIPMENT_CELL_COUNT
};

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
extern EquipmentCell EquipmentCells[EQUIPMENT_CELL_COUNT];
extern const unsigned char *EquipmentDescriptions[EQUIPMENT_DESCRIPTION_COUNT];
extern short EquipmentUnlockCommand[EQUIPMENT_UNLOCK_COMMAND_COUNT];
extern short EquipmentRefillCommand[EQUIPMENT_REFILL_COMMAND_COUNT];

void PrepareEquipmentDescription(const unsigned char *text, short line);
void DrawEquipmentDescription(short x, short y);
void UpdateMissionTraining(short updating);
void SpawnMissionArrow(short updating);

#endif
