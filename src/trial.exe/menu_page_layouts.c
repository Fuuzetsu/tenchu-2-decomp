#include "trial_menu.h"
#include "menu.h"

/* Initial layouts for the file, mission-settings and name-entry pages.
 * Disabled entries are enabled and positioned by their page controllers. */

TrialMenuImageLayout TrialMenuSaveListLayout[13] = {
    {0, 3, 130, -54, 2, 4, 2, 128, 128, 128, 0, {0, 0}},
    {0, 3, 130, 78, 2, 4, 3, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 1, 50, -80, 2, 2, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 1, 140, -80, 2, 2, 1, 128, 128, 128, 0, {0, 0}},
    {0, 2, 20, -80, 2, 4, 0, 128, 128, 128, 0, {0, 0}},
    {0, 2, 50, -80, 2, 4, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 2, 80, -80, 2, 4, 2, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 2, 110, -80, 2, 4, 3, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 25, -80, -80, 2, 1, 0, 128, 128, 128, 4, {0, 0}},
    {0, 17, -75, 40, 3, 2, 1, 128, 128, 128, 0, {0, 0}},
    {0, 17, 75, 40, 3, 2, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 0, 20, -80, 3, 2, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}},
};

TrialMenuImageLayout TrialMenuSettingsLayout[6] = {
    {MENU_IMAGE_SPRITE, 21, 0, -80, 3, 1, 0, 128, 128, 128, 4, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 3, -150, 0, 3, 4, 1, 64, 64, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 9, -110, 8, 3, 1, 0, 128, 128, 128, 0, {0, 0}},
    {0, 3, -60, 0, 3, 4, 0, 128, 128, 128, 0, {0, 0}},
    {0, 3, 48, 0, 3, 4, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}},
};

TrialMenuImageLayout TrialMenuKeyboardLayout[14] = {
    {MENU_IMAGE_SPRITE, 15, 0, 0, 2, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE, 28, 0, 8, 3, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 1, -140, -60, 3, 2, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 1, 140, -60, 3, 2, 1, 128, 128, 128, 0, {0, 0}},
    {0, 3, 132, -32, 2, 4, 2, 128, 128, 128, 0, {0, 0}},
    {0, 3, 132, 76, 2, 4, 3, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 58, -100, 70, 2, 5, 2, 64, 64, 64, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 58, -50, 70, 2, 5, 1, 64, 64, 64, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 58, 0, 70, 2, 5, 0, 64, 64, 64, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 58, 50, 70, 2, 5, 3, 64, 64, 64, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 58, 100, 70, 2, 5, 4, 64, 64, 64, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 64, -140, 70, 3, 2, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP, 64, 140, 70, 3, 2, 1, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}},
};

/* Retained notice panel. The live dialog paths use sprite 13 at (0, -25)
 * and priority 1 directly, adding their own scale; no layout reader is known. */
TrialMenuImageLayout TrialMenuRetainedNoticeLayout[2] = {
    {MENU_IMAGE_SPRITE, 13, 0, -25, 1, 1, 0, 128, 128, 128, 0, {0, 0}},
    {MENU_IMAGE_END, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0, 0}},
};
