#include "actor_control.h"

/* Clip-specific attachment changes; absent IDs use duration / 3. These are
 * MotionData.id values, independent of the ActorAction registration keys. */
WeaponMotionFrame WeaponMotionFrames[23] = {
    /* Draw clips, identified by the tables that register them. */
    {100, 7},     /* Rikimaru */
    {898, 1},     /* Ayame */
    {1135, 11},   /* Kagami */
    {941, 3},     /* Suzaku */
    {1227, 11},   /* Motohide */
    {331, 4},     /* Toda */
    {489, 0},     /* Hannya / Karasu / Mizuhebi */
    {561, 5},     /* Yasha / Karasu kunoichi / Mizuhebi kunoichi */
    {621, 10},    /* rouninja catalog */
    {859, 13},    /* roukuno catalog */
    {647, 11},    /* busi / chai catalogs */
    /* Sheathe clips in the same catalog order. */
    {101, 29},
    {1168, 23},
    {1136, 47},
    {984, 12},
    {1228, 44},
    {986, 21},
    {490, 20},
    {562, 22},
    {622, 16},
    {860, 20},
    {648, 35},
    {-1, 0},
};
