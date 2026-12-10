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
                TrialMenuPresetUnlocked[TRIAL_PRESET_MAP_UNLOCK_BASE + TRIAL_MAP_OFFICE] =
                    SaveState->trial_preset_unlocked[TRIAL_PRESET_MAP_UNLOCK_BASE + TRIAL_MAP_OFFICE] = 1;
                for (preset = 0, count = 0; preset < TRIAL_PRESET_COUNT; preset++) {
                    if (TrialMenuPresetUnlocked[preset]) {
                        TrialMenuMissionLists[TRIAL_LIST_PRESETS][count] = TrialMenuPresetSettings[preset];
                        TrialMenuPresetMissionIndices[count] = preset;
                        count++;
                    }
                }
                TrialMenuMissionCounts[TRIAL_LIST_PRESETS] = count;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialMenuOfficePresetUnlockProgress = 0;
            }
        } else
            TrialMenuOfficePresetUnlockProgress = 0;
    }
}
