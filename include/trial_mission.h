#ifndef TENCHU2_TRIAL_MISSION_H
#define TENCHU2_TRIAL_MISSION_H

#include "audio.h"
#include "trial_ai.h"
#include "trial_map.h"
#include "save_state.h"

/* The trial loop accesses this retained statistics record directly. */
#define TrialMissionStats (&SaveState->mission_statistics)

enum {
    TRIAL_TICKS_PER_SECOND = 30,
    TRIAL_MISSION_MAX_TICKS = 60 * 60 * TRIAL_TICKS_PER_SECOND,
    TRIAL_TIME_INNOCENT_PENALTY = 30 * TRIAL_TICKS_PER_SECOND,
    TRIAL_TIME_COMBAT_BONUS = 5 * TRIAL_TICKS_PER_SECOND,
    TRIAL_TIME_STEALTH_BONUS = 15 * TRIAL_TICKS_PER_SECOND,
    TRIAL_TIME_DETECTION_PENALTY = 10 * TRIAL_TICKS_PER_SECOND
};

/* Menu play repeats on RETRY. RESULTS also includes leaving a failed run,
 * whose statistics outcome disables record insertion. Editor play ignores it. */
enum TrialMissionReturn {
    TRIAL_MISSION_SHOW_RESULTS,
    TRIAL_MISSION_RETRY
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

/* Briefings add one for stealth and two for a time limit. The reach,
 * espionage and recovery completion cues add the selected character. */
enum TrialNarrationCue {
    TRIAL_NARRATION_REACH = 35,
    TRIAL_NARRATION_REACH_COMPLETE = 39,
    TRIAL_NARRATION_ASSASSINATE = 42,
    TRIAL_NARRATION_ASSASSINATE_COMPLETE = 86,
    TRIAL_NARRATION_ELIMINATE_ALL = 87,
    TRIAL_NARRATION_ELIMINATE_ALL_COMPLETE = 91,
    TRIAL_NARRATION_ESCORT = 92,
    TRIAL_NARRATION_ESCORT_COMPLETE = 96,
    TRIAL_NARRATION_PROTECT = 97,
    TRIAL_NARRATION_PROTECT_INTRO = 101,
    TRIAL_NARRATION_PROTECT_COMPLETE = 102,
    TRIAL_NARRATION_ESPIONAGE = 103,
    TRIAL_NARRATION_ESPIONAGE_COMPLETE = 107,
    TRIAL_NARRATION_RECOVER = 110,
    TRIAL_NARRATION_RECOVER_COMPLETE = 114
};

extern int TrialElapsedTicks;
extern short TrialRemainingEnemies, TrialMissionMode;
extern short TrialThemeMusic[TRIAL_MAP_COUNT];
extern char TrialMissionDataModulePath[], TrialMissionMusicPath[];
extern char TrialNarrationPath[];
extern XaTrack TrialNarrationTracks[84];
extern char TrialMissionPackFormat[], TrialMissionPackDirectory[];
extern char TrialMissionPackPath[TRIAL_RESOURCE_PATH_BYTES];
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
