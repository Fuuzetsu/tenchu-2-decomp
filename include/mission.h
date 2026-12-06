#ifndef TENCHU2_MISSION_H
#define TENCHU2_MISSION_H

#include "actor_control.h"
#include "audio.h"
#include "sequence.h"

enum {
    MISSION_TICKS_PER_SECOND = 30,
    MISSION_TIME_LIMIT_TICKS = 99 * 60 * MISSION_TICKS_PER_SECOND,
    MISSION_RESET_HOLD_TICKS = 60,
    MISSION_END_DELAY = 100,
    MISSION_DETECTED_DELAY = 200,
    MISSION_FAILURE_DELAY = 300,
    MISSION_FADE_TICKS = 64,
    MISSION_RESULTS_HANDOFF_TICKS = 16,
    MISSION_FINAL_ITEM_FREEZE_TICKS = 20,
    MISSION_MUSIC_CHECK_TICKS = 150,
    MISSION_TARGET_COUNT = 3,
    /* The original local reserves 32 shorts but shifts only thirty entries. */
    PAUSE_HISTORY_CAPACITY = 32,
    PAUSE_HISTORY_COUNT = 30,
    PAUSE_HEALING_COMMAND_COUNT = 11,
    PAUSE_POWER_COMMAND_COUNT = 26
};

enum MissionPauseMode {
    MISSION_RUNNING,
    MISSION_PAUSE_ENTER,
    MISSION_PAUSE_WAIT
};

extern Actor *MissionTargets[MISSION_TARGET_COUNT];
extern char MissionDataModulePath[], MissionWeaponArchivePath[];
extern char MissionPackFormat[], MissionPackDirectory[], PauseImagePath[];
extern char MissionFailureImageFormat[];
extern char MissionLoadingImagePath[];
extern unsigned long *MissionLoadingImage;
extern unsigned char MissionPackPrefixes[];
extern char MissionMusicPath[];
extern char TatsumaruLateModel[], TatsumaruLaborAndHarborModel[];
extern char RikimaruArmoredModel[], AyameArmoredModel[];
extern char TatsumaruArmoredLaborAndHarborModel[], TatsumaruArmoredModel[];
extern StealthEvent TatsumaruLaborShortageStealthEvents[];
extern PadButtonMap GamePadButtonMapping1[], GamePadButtonMapping2[], GamePadButtonMapping3[];
extern short PauseHealingCommand[PAUSE_HEALING_COMMAND_COUNT];
extern short PausePowerCommand[PAUSE_POWER_COMMAND_COUNT];
extern short MissionMusicRadar;

void ShowMissionLoading(short step);
void LoadMissionSound(short character, short map);
void InitMissionEquipment(void);
short SelectMissionEquipment(void);
void UpdateMissionScenario(short updating);
void InitMissionItems(void);
void FreeMissionItems(void);
void LoadMissionActors(short character, short map);
int DrawMissionMap(Actor *actor);

#endif
