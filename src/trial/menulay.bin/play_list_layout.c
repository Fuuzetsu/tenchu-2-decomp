#include "trial_menu_overlay.h"

short TrialMenuPlayListIndex = 1;
short TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
short TrialMenuPlayListSelection = 0;
short TrialMenuPlayListFirst = 0;

TrialMenuImageLayout TrialMenuPlayListLayout[14] = {
    {0, 3, 130, -60, 2, 4, 2, 128, 128, 128, 0, {0, 0}},
    {0, 3, 130, -2, 2, 4, 3, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 1, 20, -80, 2, 2, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 1, 140, -80, 2, 2, 1, 128, 128, 128, 0, {0, 0}},
    {0, 2, 20, -80, 2, 4, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 2, 50, -80, 2, 4, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 2, 80, -80, 2, 4, 2, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 2, 110, -80, 2, 4, 3, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 22, -80, -80, 2, 1, 0, 128, 128, 128, 4, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 17, -75, 40, 3, 2, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 17, 75, 40, 3, 2, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 0, 20, -80, 3, 2, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 30, 98, 48, 2, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}}
};
