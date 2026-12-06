#include "menu.h"

/* The first three rows are easy/normal/hard; the cursor follows them. */
MenuImageLayout DifficultyImageLayout[8] = {
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 60, -32, 1, 14, 7},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 60, 0, 1, 14, 8},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 60, 32, 1, 14, 9},
    {{MENU_IMAGE_SPRITE}, 11, -42, -32, 1, 0, 0},
    {{MENU_IMAGE_SPRITE}, 8, 0, 0, 2, 0, 0},
    {{MENU_IMAGE_BACKGROUND}, 0, 0, 0, 5, 0, 0},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 2, 0, -95, 1, 8, 3},
    {{MENU_IMAGE_END}, 0, 0, 0, 0, 0, 0}
};
