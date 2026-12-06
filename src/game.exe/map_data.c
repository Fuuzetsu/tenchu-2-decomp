#include "map_model.h"

/* All 24 authored map rows, including duplicate and zero-color entries. Flags govern
 * cell retention, sky/backdrop loading and even-tick sky rotation. Color row
 * zero is used at camera pitch >= 224, row one below that threshold. */
MapRenderSettings MapSettings[GAME_MAP_COUNT] = {
    {22000, MAP_KEEP_CELLS | MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{40, 96, 208}, {0, 0, 0}}}, /* GAME_MAP_TRAINING_VILLAGE */
    {16000, MAP_KEEP_CELLS, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_TRAINING_TEST */
    {22000, MAP_SKY | MAP_BACKDROP, {{0, 44, 80}, {0, 0, 0}}}, /* GAME_MAP_THIEVES_VILLAGE */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_BANDIT_VILLAGE */
    {16000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_GOHDA_CASTLE */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 8}, {0, 0, 0}}}, /* GAME_MAP_KEI_RESCUE */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 8}, {0, 0, 0}}}, /* GAME_MAP_SHADOW_PURSUIT */
    {18000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* map 07; identity unresolved */
    {18000, MAP_KEEP_CELLS | MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_TODA_WAR_CAMP */
    {20000, MAP_SKY | MAP_ROTATING_SKY, {{24, 69, 110}, {80, 80, 89}}}, /* GAME_MAP_DEMON_MOUNTAIN */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{32, 24, 64}, {96, 96, 104}}}, /* GAME_MAP_KUBON_ISLAND */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{32, 24, 64}, {96, 96, 104}}}, /* GAME_MAP_ISLAND_FORT */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_LABOR_SHORTAGE */
    {18000, MAP_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_SECRET_HARBOR */
    {21000, MAP_SKY | MAP_BACKDROP, {{237, 236, 204}, {0, 0, 0}}}, /* GAME_MAP_QUARANTINE_VILLAGE */
    {16000, MAP_SKY | MAP_ROTATING_SKY, {{0, 15, 23}, {0, 0, 0}}}, /* GAME_MAP_TEMPLE_OF_DREAMS */
    {18000, MAP_SKY | MAP_BACKDROP, {{8, 8, 20}, {0, 0, 0}}}, /* GAME_MAP_CHERRY_TREE_HILL */
    {18000, MAP_KEEP_CELLS | MAP_SKY | MAP_BACKDROP, {{125, 100, 129}, {0, 0, 0}}}, /* GAME_MAP_NINJA_VILLAGE_RAID */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_BAMBOO_FOREST */
    {18000, MAP_KEEP_CELLS, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_KANSEN_CAVERNS */
    {24000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_SEA_BATTLE_BRIEFING */
    {21000, MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_SEA_BATTLE */
    {16000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_FIRE_DEMON */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* GAME_MAP_FINAL_DAWN */
};

/* -1 disables the paired texture/palette animation. Enabled rows hold the
 * target CLUT Y followed by three source CLUT rows; the eight-frame order
 * and intervals remain in InitMapTextureAnimations. */
MapTextureAnimation MapTextureAnimations[GAME_MAP_COUNT] = {
    {123, {147, 146, 145}}, /* GAME_MAP_TRAINING_VILLAGE */
    {111, {114, 113, 112}}, /* GAME_MAP_TRAINING_TEST */
    {-1, {0, 0, 0}}, /* GAME_MAP_THIEVES_VILLAGE */
    {-1, {0, 0, 0}}, /* GAME_MAP_BANDIT_VILLAGE */
    {-1, {0, 0, 0}}, /* GAME_MAP_GOHDA_CASTLE */
    {-1, {0, 0, 0}}, /* GAME_MAP_KEI_RESCUE */
    {98, {161, 160, 159}}, /* GAME_MAP_SHADOW_PURSUIT */
    {-1, {0, 0, 0}}, /* map 07; identity unresolved */
    {-1, {0, 0, 0}}, /* GAME_MAP_TODA_WAR_CAMP */
    {100, {113, 112, 111}}, /* GAME_MAP_DEMON_MOUNTAIN */
    {123, {139, 138, 137}}, /* GAME_MAP_KUBON_ISLAND */
    {100, {110, 108, 109}}, /* GAME_MAP_ISLAND_FORT */
    {97, {112, 111, 110}}, /* GAME_MAP_LABOR_SHORTAGE */
    {129, {143, 142, 141}}, /* GAME_MAP_SECRET_HARBOR */
    {98, {120, 119, 118}}, /* GAME_MAP_QUARANTINE_VILLAGE */
    {113, {144, 146, 145}}, /* GAME_MAP_TEMPLE_OF_DREAMS */
    {-1, {0, 0, 0}}, /* GAME_MAP_CHERRY_TREE_HILL */
    {129, {173, 172, 171}}, /* GAME_MAP_NINJA_VILLAGE_RAID */
    {-1, {0, 0, 0}}, /* GAME_MAP_BAMBOO_FOREST */
    {100, {113, 112, 111}}, /* GAME_MAP_KANSEN_CAVERNS */
    {-1, {0, 0, 0}}, /* GAME_MAP_SEA_BATTLE_BRIEFING */
    {76, {140, 139, 138}}, /* GAME_MAP_SEA_BATTLE */
    {-1, {0, 0, 0}}, /* GAME_MAP_FIRE_DEMON */
    {-1, {0, 0, 0}}, /* GAME_MAP_FINAL_DAWN */
};

/* Resource-specific X/Z replacements. Target 1 changes the story header;
 * target 2 changes its second map-region record. Y bounds are untouched. */
StoryMapOverride StoryMapOverrides[9] = {
    {-64000, 64000, -16000, 144000, 4, MAP_OVERRIDE_SCRIPT_BOUNDS},
    {-48000, -112000, 80000, 96000, 18, MAP_OVERRIDE_SCRIPT_BOUNDS},
    {0, 16000, 64000, 64000, 24, MAP_OVERRIDE_SCRIPT_BOUNDS},
    {-112000, -16000, -48000, 64000, 54, MAP_OVERRIDE_SCRIPT_BOUNDS},
    {-32000, 0, 32000, 64000, 57, MAP_OVERRIDE_SECOND_REGION},
    {0, -112000, 64000, -32000, 83, MAP_OVERRIDE_SCRIPT_BOUNDS},
    {-32000, -48000, 32000, 16000, 96, MAP_OVERRIDE_SCRIPT_BOUNDS},
    {0, 64000, 48000, 96000, 113, MAP_OVERRIDE_SECOND_REGION},
    {-19000, -47000, 19000, 1000, 139, MAP_OVERRIDE_SCRIPT_BOUNDS},
};

/* Inclusive cell offsets for ((view yaw + 0x700) & 0xfff) >> 9. The paired
 * equal rows are intentional; the consumer retains its original edge clamps. */
MapViewWindow MapViewWindows[8] = {
    {-2, -2, 1, 1},
    {-2, -2, 1, 1},
    {-2, -1, 1, 2},
    {-2, -1, 1, 2},
    {-1, -1, 2, 2},
    {-1, -1, 2, 2},
    {-1, -2, 2, 1},
    {-1, -2, 2, 1},
};
