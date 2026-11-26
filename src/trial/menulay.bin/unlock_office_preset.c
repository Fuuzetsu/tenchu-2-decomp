#include "trial_menu_overlay.h"
#include "save_state.h"
#include "audio.h"

/* Preset 15 uses the office map; this flag also opens map 11 in the editor. */
void CheckTrialOfficePresetUnlockCode(void)
{
    short pressed = TrialMenuPressedInput;
    int preset;
    int count;

    if (pressed) {
        if (pressed ==
            TrialMenuOfficePresetUnlockSequence[TrialMenuOfficePresetUnlockProgress]) {
            TrialMenuOfficePresetUnlockProgress++;
            if (TrialMenuOfficePresetUnlockSequence[TrialMenuOfficePresetUnlockProgress] == -1) {
                TrialMenuPresetUnlocked[15] = SaveState->trial_preset_unlocked[15] = 1;
                for (preset = 0, count = 0; preset < 32; preset++) {
                    if (TrialMenuPresetUnlocked[preset]) {
                        TrialMenuMissionLists[1][count] = TrialMenuPresetSettings[preset];
                        TrialMenuPresetMissionIndices[count] = preset;
                        count++;
                    }
                }
                TrialMenuMissionCounts[1] = count;
                PlaySoundEffect(2, 127);
                TrialMenuOfficePresetUnlockProgress = 0;
            }
        } else
            TrialMenuOfficePresetUnlockProgress = 0;
    }
}
