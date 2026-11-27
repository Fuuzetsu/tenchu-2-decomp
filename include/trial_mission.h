#ifndef TENCHU2_TRIAL_MISSION_H
#define TENCHU2_TRIAL_MISSION_H

#include "audio.h"
#include "trial_ai.h"
#include "trial_map.h"
#include "save_state.h"

/* The trial loop accesses this retained statistics record directly. */
#define TrialMissionStats (&SaveState->mission_statistics)

enum {
    TRIAL_TICKS_PER_SECOND = 30
};

/* The editor playtest skips the menu's retry prompt. */
enum TrialMissionEntryMode {
    TRIAL_MISSION_FROM_EDITOR = 0,
    TRIAL_MISSION_FROM_MENU = 1
};

/* Numeric values select the four time-adjustment notice atlas rows. */
enum TrialTimeNoticeKind {
    TRIAL_NOTICE_STEALTH_KILL = 0,
    TRIAL_NOTICE_COMBAT_KILL = 1,
    TRIAL_NOTICE_DETECTED = 2,
    TRIAL_NOTICE_INNOCENT_KILLED = 3
};

extern int TrialElapsedTicks;
extern short TrialRemainingEnemies, TrialMissionMode;
extern short TrialThemeMusic[];
extern char TrialMissionDataModulePath[], TrialMissionMusicPath[];
extern char TrialNarrationPath[], TrialNarrationTracks[];
extern char TrialMissionPackFormat[], TrialMissionPackDirectory[];
extern char TrialMissionPackPath[];
extern unsigned char TrialMissionPackPrefixes[];
extern char TrialPauseImagePath[], TrialQuitImagePath[];
extern VECTOR TrialActorSpawnOrigin;
extern int TrialPlacementItems[4];

short RunTrialMission(void);
void SetupTrialMissionActors(void);
TrialActorWaypoint *CreateTrialActorPatrol(Actor *actor, short placement);
void FreeTrialActorPatrols(void);
void CountTrialRemainingEnemies(short force);
void StopTrialActorThinking(void);
void InitTrialMissionHud(void);
void DrawTrialMissionHud(void);
void ResetTrialFailurePrompt(short unused);
void DrawTrialFailurePrompt(void);
void ShowTrialTimeNotice(short event);
void DrawTrialTimeNotice(void);
void DrawTrialMissionTimer(void);
void DrawTrialPauseImage(void *image, int x, int y);

#endif
