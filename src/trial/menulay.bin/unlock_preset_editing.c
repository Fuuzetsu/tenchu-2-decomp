#include "trial_menu_overlay.h"
#include "save_state.h"
#include "menu.h"
#include "audio.h"

void CheckTrialPresetEditUnlockCode(void)
{
    short pressed;
    if ((TrialMenuInput & MENU_BUTTON_TRIANGLE) && (pressed = TrialMenuPressedInput) != 0) {
        if (pressed ==
            TrialMenuPresetEditUnlockSequence[TrialMenuPresetEditUnlockProgress]) {
            TrialMenuPresetEditUnlockProgress++;
            if (TrialMenuPresetEditUnlockSequence[TrialMenuPresetEditUnlockProgress] == -1) {
                TrialMenuPresetEditingEnabled = SaveState->trial_preset_editing_enabled = 1;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialMenuPresetEditUnlockProgress = 0;
            }
        } else
            TrialMenuPresetEditUnlockProgress = 0;
    }
}
