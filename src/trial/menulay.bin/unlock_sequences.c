#include "trial_menu_overlay.h"
#include "menu.h"
#include "pad.h"

unsigned char TrialMenuPresetUnlockProgress = 0;
short TrialMenuPresetUnlockSequence[6] = {
    PAD_LEFT, PAD_RIGHT, PAD_UP, PAD_DOWN, PAD_DOWN, -1
};
unsigned short TrialMenuPresetUnlockHeld[6] = {
    MENU_BUTTON_L2 | MENU_BUTTON_R2,
    MENU_BUTTON_L2 | MENU_BUTTON_R2,
    MENU_BUTTON_TRIANGLE,
    MENU_BUTTON_SQUARE,
    MENU_BUTTON_SQUARE,
    0xffff
};

unsigned char TrialMenuOfficePresetUnlockProgress = 0;
short TrialMenuOfficePresetUnlockSequence[9] = {
    MENU_BUTTON_TRIANGLE, (short)MENU_BUTTON_SQUARE,
    MENU_BUTTON_TRIANGLE, (short)MENU_BUTTON_SQUARE,
    MENU_BUTTON_R2, MENU_BUTTON_L2, MENU_BUTTON_R2, MENU_BUTTON_L2, -1
};

unsigned char TrialMenuPresetEditUnlockProgress = 0;
short TrialMenuPresetEditUnlockSequence[7] = {
    PAD_UP, PAD_UP, PAD_DOWN, PAD_DOWN, PAD_LEFT, PAD_RIGHT, -1
};
