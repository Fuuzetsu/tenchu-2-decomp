#include "item.h"

/* Five colored-rice markers followed by the player's position. */
VECTOR *ItemMarkerPositions[ITEM_MARKER_COUNT] = {0, 0, 0, 0, 0, 0};

CVECTOR ItemMarkerColors[ITEM_MARKER_COUNT] = {
    {255, 0, 0, 0},
    {0, 0, 255, 0},
    {255, 255, 0, 0},
    {127, 0, 127, 0},
    {64, 64, 64, 0},
    {0, 128, 0, 0}
};

/* Applied after dividing world coordinates by ten, with a signed >> 16. */
short MapExplorationScales[24] = {
    690, 973, 304, 304, 616, 643, 549, 0,
    368, 549, 310, 328, 618, 481, 437, 366,
    489, 690, 610, 683, 4850, 214, 427, 460
};

#define MAP_ORIGIN(x, y) ((x) | ((y) << 8))

/* Each record's Y is a strict lower bound in world-units / 10. The last
 * -32760 threshold is still compared normally; it is not a terminator.
 * Keep the records contiguous: neither consumer bounds its layer search. */
MapExplorationLayer MapExplorationLayerData[31] = {
    {-6100, -32760, 4500, MAP_ORIGIN(0, 0)},       /* map 00 */
    {267, -32760, 933, MAP_ORIGIN(80, 45)},        /* map 01 */
    {-5400, -32760, 12800, MAP_ORIGIN(48, 9)},     /* map 02 */
    {-5400, -32760, 12800, MAP_ORIGIN(48, 9)},     /* map 03 */
    {2300, 50, -400, MAP_ORIGIN(143, 79)},         /* map 04, six layers */
    {1500, -600, 25, MAP_ORIGIN(92, 75)},
    {900, -1200, 600, MAP_ORIGIN(29, 70)},
    {2700, -2100, -800, MAP_ORIGIN(126, 29)},
    {2525, -2700, -700, MAP_ORIGIN(78, 27)},
    {2800, -32760, -600, MAP_ORIGIN(40, 28)},
    {1200, -32760, 950, MAP_ORIGIN(81, 55)},       /* map 05 */
    {-5680, -32760, 9780, MAP_ORIGIN(15, 9)},      /* map 06 */
    {0, -32760, 0, MAP_ORIGIN(0, 0)},             /* map 07, zero scale */
    {1100, -32760, 100, MAP_ORIGIN(81, 57)},       /* map 08 */
    {300, -32760, 200, MAP_ORIGIN(81, 58)},        /* map 09 */
    {4000, -32760, 2000, MAP_ORIGIN(81, 58)},      /* map 10 */
    {3800, -32760, 2200, MAP_ORIGIN(85, 72)},      /* map 11 */
    {895, -32760, 6895, MAP_ORIGIN(83, 52)},       /* map 12 */
    {-2114, -32760, -5464, MAP_ORIGIN(65, 108)},   /* map 13 */
    {-7830, -32760, 7450, MAP_ORIGIN(39, 6)},      /* map 14 */
    {0, -32760, -6400, MAP_ORIGIN(80, 58)},        /* map 15 */
    {1900, -32760, -1100, MAP_ORIGIN(81, 58)},     /* map 16 */
    {-6100, -32760, 4500, MAP_ORIGIN(0, 0)},       /* map 17 */
    {3807, -32760, -6257, MAP_ORIGIN(73, 68)},     /* map 18 */
    {10104, -32760, 2504, MAP_ORIGIN(154, 40)},    /* map 19 */
    {-750, -32760, 450, MAP_ORIGIN(23, 25)},       /* map 20 */
    {-2000, -32760, 13500, MAP_ORIGIN(73, 19)},    /* map 21 */
    {2400, 250, -250, MAP_ORIGIN(133, 44)},        /* map 22, three layers */
    {1500, -300, -2200, MAP_ORIGIN(81, 54)},
    {2800, -32760, -2200, MAP_ORIGIN(36, 54)},
    {0, -32760, -2250, MAP_ORIGIN(80, 56)}         /* map 23 */
};

MapExplorationLayer *MapExplorationLayers[24] = {
    &MapExplorationLayerData[0], &MapExplorationLayerData[1],
    &MapExplorationLayerData[2], &MapExplorationLayerData[3],
    &MapExplorationLayerData[4], &MapExplorationLayerData[10],
    &MapExplorationLayerData[11], &MapExplorationLayerData[12],
    &MapExplorationLayerData[13], &MapExplorationLayerData[14],
    &MapExplorationLayerData[15], &MapExplorationLayerData[16],
    &MapExplorationLayerData[17], &MapExplorationLayerData[18],
    &MapExplorationLayerData[19], &MapExplorationLayerData[20],
    &MapExplorationLayerData[21], &MapExplorationLayerData[22],
    &MapExplorationLayerData[23], &MapExplorationLayerData[24],
    &MapExplorationLayerData[25], &MapExplorationLayerData[26],
    &MapExplorationLayerData[27], &MapExplorationLayerData[30]
};
