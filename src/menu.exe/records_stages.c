#include "menu.h"

/* Per-character mission order; 255 terminates each available stage list. */
unsigned char RecordStageOrder[3][12] = {
    {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 255},
    {0, 11, 12, 13, 14, 15, 16, 17, 8, 9, 18, 255},
    {19, 20, 21, 22, 23, 24, 25, 255, 255, 255, 255, 255},
};
