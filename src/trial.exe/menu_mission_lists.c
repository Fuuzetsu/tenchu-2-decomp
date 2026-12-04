#include "trial_menu.h"

/* The two card caches have distinct fixed backing addresses. Their full
 * storage extents remain outside this initializer's ownership. */
extern TrialMenuMissionSettings TrialMenuCardSettings0[];
extern TrialMenuMissionSettings TrialMenuCardSettings1[];

TrialMenuMissionSettings *TrialMenuMissionLists[TRIAL_LIST_COUNT] = {
    &TrialMenuWorkingSettings,
    0, /* InitTrialMenuPreviews allocates the unlocked preset list. */
    TrialMenuCardSettings0,
    TrialMenuCardSettings1
};
