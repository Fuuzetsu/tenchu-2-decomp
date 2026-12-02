#include "menu.h"

/* The choices continue into the shared backdrop and its terminator. The load
 * and save dialogs start drawing directly at that backdrop. */
MenuImageLayout SaveOptionsImageLayout[6] = {
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 10, -32, 1, 14, 6},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 10, 0, 1, 14, 5},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 10, 32, 1, 14, 4},
    {{MENU_IMAGE_SPRITE}, 11, -64, -32, 1, 0, 0},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 12, 80, 32, 1, 14, 3},
    {{MENU_IMAGE_SPRITE}, 8, 0, 0, 2, 0, 0},
};

MenuImageLayout SaveOptionsBackdropLayout[3] = {
    {{MENU_IMAGE_BACKGROUND}, 0, 0, 0, 5, 0, 0},
    {{MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP}, 2, 0, -95, 1, 8, 1},
    {{MENU_IMAGE_END}, 0, 0, 0, 0, 0, 0},
};
