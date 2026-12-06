#include "mission_results.h"
#include "item_kind.h"
#include "movie.h"
#include "sequence.h"

/* Indexed by the sequence resource, including the three unused zero slots.
 * RunMovieSequence stops three frames before each nonzero count. */
int GameMovieFrameCounts[13] = {
    0, 405, 1178, 0, 311, 375, 1363, 1375, 965, 1030, 1203, 0, 2705
};

/* Grand Master totals and their newly available inventory items. The same
 * seven item IDs also select the restricted random/guaranteed reward rules. */
MissionRankReward MissionRankRewards[MISSION_RANK_REWARD_COUNT] = {
    {2, ITEM_SLEEPING_BOMB}, {4, ITEM_INVISIBILITY}, {6, ITEM_FIRE_ARROW},
    {10, ITEM_TELEPORT}, {15, ITEM_ARMOR}, {20, ITEM_FIRE_BREATH},
    {25, ITEM_RESURRECTION}
};

/* Map/image pairs for Rikimaru, Ayame and Tatsumaru. Consumers scan all twelve
 * rows, so the five 255/255 entries in Tatsumaru's row remain ordinary values. */
MissionTitle MissionTitles[CAMPAIGN_CHARACTER_COUNT][MISSION_TITLE_COUNT] = {
    {
        {0, 0}, {1, 1}, {2, 2}, {4, 3}, {8, 4}, {9, 5},
        {13, 6}, {15, 7}, {17, 8}, {18, 9}, {19, 10}, {21, 11}
    },
    {
        {0, 0}, {1, 1}, {3, 12}, {5, 13}, {8, 14}, {10, 15},
        {11, 16}, {14, 17}, {16, 18}, {18, 9}, {19, 10}, {22, 19}
    },
    {
        {6, 20}, {8, 21}, {12, 22}, {13, 23}, {14, 24}, {17, 25},
        {23, 26}, {255, 255}, {255, 255}, {255, 255}, {255, 255}, {255, 255}
    }
};
