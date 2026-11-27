#ifndef TENCHU2_MISSION_MENU_H
#define TENCHU2_MISSION_MENU_H

#include "menu.h"
#include "motion.h"

extern char MissionMenuImagePath[], MissionMenuFontPath[];
extern char MissionMenuRikimaruName[], MissionMenuAyameName[], MissionMenuTatsumaruName[];
extern char MissionMenuTextureFormat[], MissionMenuModelFormat[], MissionMenuModelDirectory[];
extern char MissionMenuMusicPath[];
typedef struct MissionMenuBriefing {
    char *lines[3];
} MissionMenuBriefing;

/* Eleven slots each for Rikimaru/Ayame, followed by Tatsumaru's seven.
 * The selector uses character * 11 + selected; RecordStageOrder stops at seven
 * for Tatsumaru. TitleImageLayout follows the actual 29-entry table. */
extern MissionMenuBriefing MissionMenuBriefings[29];
extern MenuImageLayout MissionMenuImageLayout[19];
extern MotionRegistry MissionMenuMotions[7];
/* Newest changed input first, including releases and held-button combinations. */
extern short MissionMenuUnlockCharacterInput[26], MissionMenuUnlockMissionsInput[18];

#endif
