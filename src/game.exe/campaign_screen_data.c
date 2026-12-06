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
        {GAME_MAP_TRAINING_VILLAGE, 0},
        {GAME_MAP_TRAINING_TEST, 1},
        {GAME_MAP_THIEVES_VILLAGE, 2},
        {GAME_MAP_GOHDA_CASTLE, 3},
        {GAME_MAP_TODA_WAR_CAMP, 4},
        {GAME_MAP_DEMON_MOUNTAIN, 5},
        {GAME_MAP_SECRET_HARBOR, 6},
        {GAME_MAP_TEMPLE_OF_DREAMS, 7},
        {GAME_MAP_NINJA_VILLAGE_RAID, 8},
        {GAME_MAP_BAMBOO_FOREST, 9},
        {GAME_MAP_KANSEN_CAVERNS, 10},
        {GAME_MAP_SEA_BATTLE, 11}
    },
    {
        {GAME_MAP_TRAINING_VILLAGE, 0},
        {GAME_MAP_TRAINING_TEST, 1},
        {GAME_MAP_BANDIT_VILLAGE, 12},
        {GAME_MAP_KEI_RESCUE, 13},
        {GAME_MAP_TODA_WAR_CAMP, 14},
        {GAME_MAP_KUBON_ISLAND, 15},
        {GAME_MAP_ISLAND_FORT, 16},
        {GAME_MAP_QUARANTINE_VILLAGE, 17},
        {GAME_MAP_CHERRY_TREE_HILL, 18},
        {GAME_MAP_BAMBOO_FOREST, 9},
        {GAME_MAP_KANSEN_CAVERNS, 10},
        {GAME_MAP_FIRE_DEMON, 19}
    },
    {
        {GAME_MAP_SHADOW_PURSUIT, 20},
        {GAME_MAP_TODA_WAR_CAMP, 21},
        {GAME_MAP_LABOR_SHORTAGE, 22},
        {GAME_MAP_SECRET_HARBOR, 23},
        {GAME_MAP_QUARANTINE_VILLAGE, 24},
        {GAME_MAP_NINJA_VILLAGE_RAID, 25},
        {GAME_MAP_FINAL_DAWN, 26},
        {255, 255},
        {255, 255},
        {255, 255},
        {255, 255},
        {255, 255}
    }
};
