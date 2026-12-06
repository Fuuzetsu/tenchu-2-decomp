#ifndef TENCHU2_MISSION_RESULTS_H
#define TENCHU2_MISSION_RESULTS_H

#include "graphics.h"

enum {
    MISSION_SCORE_STEALTH_KILL = 20,
    MISSION_SCORE_COMBAT_KILL = 5,
    MISSION_SCORE_UNSEEN_BONUS = 400,
    MISSION_SCORE_DETECTION_PENALTY = 30,
    MISSION_SCORE_INNOCENT_PENALTY = 150,
    MISSION_SCORE_PER_RANK = 100,
    MISSION_RANK_GRAND_MASTER = 6,
    MISSION_RANK_COUNT = 7,
    MISSION_REPLENISH_MIN_RANK = 4,
    MISSION_RANK_REWARD_COUNT = 7,
    RESULT_NUMBER_PLUS = 10,
    RESULT_NUMBER_MINUS = 11,
    RESULT_NUMBER_GLYPH_COUNT = 12,
    RESULT_NUMBER_ADVANCE = 8
};

typedef struct MissionRankReward {
    unsigned char grand_masters, item;
} MissionRankReward;

extern MissionRankReward MissionRankRewards[MISSION_RANK_REWARD_COUNT];
extern GsSPRITE *ResultNumberSprite;
extern char ResultsImagePath[], ResultNumbersImagePath[], ResultRanksImagePath[];
extern char ResultMinutesFormat[], ResultSecondsFormat[], ResultTenthsFormat[];
extern char ResultCountFormat[], ResultEffortFormat[], ResultScoreFormat[];

void DrawResultNumber(char *text, short x, short y);

#endif
