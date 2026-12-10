#include "trial_menu.h"

TrialMenuMissionSettings *TrialMenuMissionLists[TRIAL_LIST_COUNT] = {
    &TrialMenuWorkingSettings,
    0, /* InitTrialMenuPreviews allocates the unlocked preset list. */
    TrialMenuCardSettings0,
    TrialMenuCardSettings1
};
