#include "trial_menu_overlay.h"
#include "menu.h"

short TrialMenuTitleSelection = 0;
short TrialMenuTitleSlideTicks = 0;

TrialMenuImageLayout TrialMenuTitleLayout[7] = {
    {MENU_IMAGE_SPRITE, 7, 0, 0, 2, 1, 0, 128, 128, 128, 4, {0, 0}},
    {MENU_IMAGE_SPRITE, 5, 0, 0, 2, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 6, 0, 0, 2, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 14, 0, -20, 2, 1, 0, 128, 128, 128, 4, {0, 0}},
    {MENU_IMAGE_SPRITE, 4, 0, 40, 2, 1, 0, 128, 128, 128, 4, {0, 0}},
    {MENU_IMAGE_SPRITE, 27, 0, -80, 2, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}}
};
