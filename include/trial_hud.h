#ifndef TENCHU2_TRIAL_HUD_H
#define TENCHU2_TRIAL_HUD_H

#include "hud.h"
#include "trial_mission.h"

enum {
    TRIAL_CLOCK_GLYPH_COUNT = 12,
    TRIAL_CLOCK_COLON = 10,
    TRIAL_CLOCK_DECIMAL = 11,
    TRIAL_CLOCK_CHARACTER_COUNT = 7,
    TRIAL_CLOCK_CHARACTER_WIDTH = 12,
    TRIAL_ENEMY_ICON_COUNT = 2,
    TRIAL_ENEMY_ICON_GROUP = 5,
    TRIAL_NOTICE_ROW_SHIFT = 4,
    TRIAL_NOTICE_ROW_HEIGHT = 1 << TRIAL_NOTICE_ROW_SHIFT,
    TRIAL_NOTICE_ROW_COUNT = 8,
    TRIAL_NOTICE_COUNTDOWN_ROW = 4,
    TRIAL_NOTICE_DURATION = 128,
    TRIAL_NOTICE_ZOOM_END = 120,
    TRIAL_NOTICE_FADE_START = 64,
    TRIAL_FAILURE_PROMPT_DURATION = 180,
    TRIAL_FAILURE_PROMPT_FADE_TICKS = 32,
    TRIAL_PROMPT_LABEL_ROWS = 5,
    TRIAL_PROMPT_ROW_HEIGHT = 16
};

extern GsSPRITE TrialClockSprite, TrialEnemyCountSprites[TRIAL_ENEMY_ICON_COUNT];
extern GsSPRITE TrialObjectiveSprite, TrialTimeNoticeTemplate, TrialTimeNoticeSprite;
extern GsSPRITE TrialTimeLimitSprite, TrialPromptLabelSprite, TrialPromptActionSprite;
extern GsSPRITE TrialPromptSprite, TrialFailureIntroSprite, TrialFailureChoiceSprite;
extern int TrialTimeNoticeTicks, TrialFailurePromptTicks, TrialDisplayedTicks;
extern char TrialHudArchivePath[];

void DrawTrialClock(short x, short y, int ticks);

#endif
