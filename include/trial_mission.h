#ifndef TENCHU2_TRIAL_MISSION_H
#define TENCHU2_TRIAL_MISSION_H

#include "trial_ai.h"
#include "trial_map.h"

/* The trial loop accesses this retained statistics record directly. */
#define TrialMissionStats ((MissionStatistics *)0x800107e0)

extern int TrialElapsedTicks;
extern short TrialRemainingEnemies, TrialMissionMode;
extern short TrialThemeMusic[];
extern char TrialMissionDataModulePath[], TrialMissionMusicPath[];
extern char TrialMissionMusicTracks[], TrialNarrationPath[], TrialNarrationTracks[];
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
