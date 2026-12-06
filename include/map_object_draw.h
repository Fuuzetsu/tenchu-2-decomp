#ifndef TENCHU2_MAP_OBJECT_DRAW_H
#define TENCHU2_MAP_OBJECT_DRAW_H

int abs(int value);

enum {
    MAP_OBJECT_TALL_HEIGHT = 700,
    MAP_OBJECT_FULL_RANGE_HEIGHT = 2000, /* Trial static objects only. */
    MAP_OBJECT_SCREEN_NEAR_RANGE = 3000,
    MAP_OBJECT_VIEW_Y_LIMIT = 1500 /* View target Y minus view eye Y. */
};

/* Object range is the largest absolute axis delta, not Euclidean distance.
 * Keep signed abs and the original ternary order, including INT_MIN behavior. */
static inline int GetMapObjectAxisRange(int x, int y, int z)
{
    return abs(x) > abs(y) ? (abs(x) > abs(z) ? abs(x) : abs(z))
                           : (abs(y) > abs(z) ? abs(y) : abs(z));
}

#endif
