#include "trial_menu_overlay.h"
#include "menu.h"

short TrialMenuBriefingCharacter = 0;
short TrialMenuBriefingInputDisabled = 0;

TrialMenuImageLayout TrialMenuBriefingLayout[12] = {
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 11, 100, 82, 3, 3, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 10, -118, -40, 3, 6, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 10, -118, -10, 3, 6, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 10, -118, 20, 3, 6, 2, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 10, -118, 50, 3, 6, 3, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 10, -118, 65, 3, 6, 4, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 10, -118, 80, 3, 6, 5, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 3, 60, 80, 2, 4, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 3, 140, 79, 2, 4, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 26, 0, -88, 3, 1, 0, 128, 128, 128, 0, {0, 0}},
    {0, 42, 20, -20, 3, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}}
};
