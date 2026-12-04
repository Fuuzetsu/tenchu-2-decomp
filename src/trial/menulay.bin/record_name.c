#include "trial_menu_overlay.h"
#include "save_state.h"

char *strncpy(char *destination, const char *source, unsigned int count);
void *memcpy(void *destination, const void *source, unsigned int bytes);

int UpdateTrialRecordName(void)
{
    unsigned char seed;
    int preset, count;
    int result = TRIAL_MENU_RECORD_NAME;

    if (UpdateTrialNameEntry() == TRIAL_MENU_RETURN_PREVIOUS) {
        TrialMenuNameAccepted = 0;
        if (TrialMenuName[0])
            strncpy(TrialMissionSettingsData.records[TrialMenuRecordIndex].name, TrialMenuName, 8);
        else
            strncpy(TrialMissionSettingsData.records[TrialMenuRecordIndex].name,
                    TrialMenuCharacterNames[SaveState->selected_character + 1], 8);
        strncpy(TrialMenuInitialName, TrialMissionSettingsData.records[TrialMenuRecordIndex].name, 8);
        if (TrialMenuSelectedPath)
            *TrialMenuSelectedSettings = TrialMissionSettingsData;
        else {
            memcpy(TrialMenuPresetRecords[TrialMenuPresetMissionIndices[TrialMenuPlayedPreset]],
                   TrialMissionSettingsData.records, sizeof(TrialMissionSettingsData.records));
            memcpy(TrialMenuMissionLists[TRIAL_LIST_PRESETS][TrialMenuPlayedPreset].records,
                   TrialMissionSettingsData.records, sizeof(TrialMissionSettingsData.records));
            memcpy(TrialMenuPresetSettings[TrialMenuPresetMissionIndices[TrialMenuPlayedPreset]].records,
                   TrialMissionSettingsData.records, sizeof(TrialMissionSettingsData.records));
            /* Each record retains its code seed; the save keeps the best run
             * separately for the preset list previews. */
            seed = BuildTrialRecordCode(0, 0, 0);
            TrialEditorMissionData.record_code_seeds[TrialMenuRecordIndex] = seed;
            TrialMenuMissionLists[TRIAL_LIST_PRESETS][TrialMenuPlayedPreset].record_code_seeds[TrialMenuRecordIndex] = seed;
            TrialMenuPresetSettings[TrialMenuPresetMissionIndices[TrialMenuPlayedPreset]].record_code_seeds[TrialMenuRecordIndex] = seed;
            if (TrialMenuRecordIndex == 0)
                TrialMenuPresetCodeSeeds[TrialMenuPresetMissionIndices[TrialMenuPlayedPreset]] = seed;
            /* Completing a first-set preset unlocks its second-set partner. */
            if (TrialMenuPresetMissionIndices[TrialMenuPlayedPreset] < TRIAL_PRESET_SET_COUNT) {
                TrialMenuPresetUnlocked[TrialMenuPresetMissionIndices[TrialMenuPlayedPreset] + TRIAL_PRESET_SET_COUNT] =
                    SaveState->trial_preset_unlocked[TrialMenuPresetMissionIndices[TrialMenuPlayedPreset] + TRIAL_PRESET_SET_COUNT] = 1;
                for (preset = 0, count = 0; preset < TRIAL_PRESET_COUNT; preset++) {
                    if (TrialMenuPresetUnlocked[preset]) {
                        TrialMenuMissionLists[TRIAL_LIST_PRESETS][count] = TrialMenuPresetSettings[preset];
                        TrialMenuPresetMissionIndices[count] = preset;
                        count++;
                    }
                }
                TrialMenuMissionCounts[TRIAL_LIST_PRESETS] = count;
            }
        }
        result = TRIAL_MENU_RESULTS;
    }
    return result;
}
