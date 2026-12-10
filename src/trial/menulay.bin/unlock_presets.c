#include "trial_menu_overlay.h"
#include "save_state.h"
#include "audio.h"

void CheckTrialPresetUnlockCode(void)
{
    short pressed;
    int preset;
    int count;

    if ((TrialMenuInput & TrialMenuPresetUnlockHeld[TrialMenuPresetUnlockProgress]) ==
        TrialMenuPresetUnlockHeld[TrialMenuPresetUnlockProgress] &&
        (pressed = TrialMenuPressedInput & ~TrialMenuPresetUnlockHeld[TrialMenuPresetUnlockProgress]) != 0) {
        if (pressed == TrialMenuPresetUnlockSequence[TrialMenuPresetUnlockProgress]) {
            TrialMenuPresetUnlockProgress++;
            if (TrialMenuPresetUnlockSequence[TrialMenuPresetUnlockProgress] == -1) {
                for (preset = 0; preset < 14; preset++)
                    TrialMenuPresetUnlocked[preset] = SaveState->trial_preset_unlocked[preset] = 1;
                for (preset = 0, count = 0; preset < TRIAL_PRESET_COUNT; preset++) {
                    if (TrialMenuPresetUnlocked[preset]) {
                        TrialMenuMissionLists[TRIAL_LIST_PRESETS][count] = TrialMenuPresetSettings[preset];
                        TrialMenuPresetMissionIndices[count] = preset;
                        count++;
                    }
                }
                TrialMenuMissionCounts[TRIAL_LIST_PRESETS] = count;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialMenuPresetUnlockProgress = 0;
            }
        } else
            TrialMenuPresetUnlockProgress = 0;
    }
}
