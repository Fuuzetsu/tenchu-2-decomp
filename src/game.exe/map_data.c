#include "map_model.h"

/* All 24 authored map rows, including duplicate and zero-color entries. Flags govern
 * cell retention, sky/backdrop loading and even-tick sky rotation. Color row
 * zero is used at camera pitch >= 224, row one below that threshold. */
MapRenderSettings MapSettings[24] = {
    {22000, MAP_KEEP_CELLS | MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{40, 96, 208}, {0, 0, 0}}}, /* map 00 */
    {16000, MAP_KEEP_CELLS, {{0, 0, 0}, {0, 0, 0}}}, /* map 01 */
    {22000, MAP_SKY | MAP_BACKDROP, {{0, 44, 80}, {0, 0, 0}}}, /* map 02 */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 03 */
    {16000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* map 04 */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 8}, {0, 0, 0}}}, /* map 05 */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 8}, {0, 0, 0}}}, /* map 06 */
    {18000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* map 07 */
    {18000, MAP_KEEP_CELLS | MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 08 */
    {20000, MAP_SKY | MAP_ROTATING_SKY, {{24, 69, 110}, {80, 80, 89}}}, /* map 09 */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{32, 24, 64}, {96, 96, 104}}}, /* map 10 */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{32, 24, 64}, {96, 96, 104}}}, /* map 11 */
    {18000, MAP_SKY | MAP_BACKDROP | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 12 */
    {18000, MAP_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 13 */
    {21000, MAP_SKY | MAP_BACKDROP, {{237, 236, 204}, {0, 0, 0}}}, /* map 14 */
    {16000, MAP_SKY | MAP_ROTATING_SKY, {{0, 15, 23}, {0, 0, 0}}}, /* map 15 */
    {18000, MAP_SKY | MAP_BACKDROP, {{8, 8, 20}, {0, 0, 0}}}, /* map 16 */
    {18000, MAP_KEEP_CELLS | MAP_SKY | MAP_BACKDROP, {{125, 100, 129}, {0, 0, 0}}}, /* map 17 */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 18 */
    {18000, MAP_KEEP_CELLS, {{0, 0, 0}, {0, 0, 0}}}, /* map 19 */
    {24000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* map 20 */
    {21000, MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 21 */
    {16000, 0, {{0, 0, 0}, {0, 0, 0}}}, /* map 22 */
    {18000, MAP_SKY | MAP_ROTATING_SKY, {{0, 0, 0}, {0, 0, 0}}}, /* map 23 */
};

/* -1 disables the paired texture/palette animation. Enabled rows hold the
 * target CLUT Y followed by three source CLUT rows; the eight-frame order
 * and intervals remain in InitMapTextureAnimations. */
MapTextureAnimation MapTextureAnimations[24] = {
    {123, {147, 146, 145}}, /* map 00 */
    {111, {114, 113, 112}}, /* map 01 */
    {-1, {0, 0, 0}}, /* map 02 */
    {-1, {0, 0, 0}}, /* map 03 */
    {-1, {0, 0, 0}}, /* map 04 */
    {-1, {0, 0, 0}}, /* map 05 */
    {98, {161, 160, 159}}, /* map 06 */
    {-1, {0, 0, 0}}, /* map 07 */
    {-1, {0, 0, 0}}, /* map 08 */
    {100, {113, 112, 111}}, /* map 09 */
    {123, {139, 138, 137}}, /* map 10 */
    {100, {110, 108, 109}}, /* map 11 */
    {97, {112, 111, 110}}, /* map 12 */
    {129, {143, 142, 141}}, /* map 13 */
    {98, {120, 119, 118}}, /* map 14 */
    {113, {144, 146, 145}}, /* map 15 */
    {-1, {0, 0, 0}}, /* map 16 */
    {129, {173, 172, 171}}, /* map 17 */
    {-1, {0, 0, 0}}, /* map 18 */
    {100, {113, 112, 111}}, /* map 19 */
    {-1, {0, 0, 0}}, /* map 20 */
    {76, {140, 139, 138}}, /* map 21 */
    {-1, {0, 0, 0}}, /* map 22 */
    {-1, {0, 0, 0}}, /* map 23 */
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
