#ifndef TENCHU2_TRIAL_HUD_H
#define TENCHU2_TRIAL_HUD_H

#include "hud.h"
#include "trial_mission.h"

extern GsSPRITE TrialClockSprite, TrialEnemyCountSprites[2];
extern GsSPRITE TrialObjectiveSprite, TrialTimeNoticeTemplate, TrialTimeNoticeSprite;
extern GsSPRITE TrialTimeLimitSprite, TrialPromptLabelSprite, TrialPromptActionSprite;
extern GsSPRITE TrialPromptSprite, TrialFailureIntroSprite, TrialFailureChoiceSprite;
extern int TrialTimeNoticeTicks, TrialFailurePromptTicks, TrialDisplayedTicks;
extern char TrialHudArchivePath[];

void DrawTrialClock(short x, short y, int ticks);

#endif
