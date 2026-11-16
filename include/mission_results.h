#ifndef TENCHU2_MISSION_RESULTS_H
#define TENCHU2_MISSION_RESULTS_H

#include "graphics.h"

typedef struct MissionRankReward {
    unsigned char grand_masters, item;
} MissionRankReward;

extern MissionRankReward MissionRankRewards[7];
extern GsSPRITE *ResultNumberSprite;
extern char ResultsImagePath[], ResultNumbersImagePath[], ResultRanksImagePath[];
extern char ResultMinutesFormat[], ResultSecondsFormat[], ResultTenthsFormat[];
extern char ResultCountFormat[], ResultEffortFormat[], ResultScoreFormat[];

void DrawResultNumber(char *text, short x, short y);

#endif
