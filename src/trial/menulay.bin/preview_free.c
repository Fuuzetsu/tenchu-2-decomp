#include "trial_menu_overlay.h"
#include "trial_actor.h"
#include "memory.h"

void FreeTrialMenuPreviews(void)
{
    int i;

    vfree(TrialMenuMissionLists[TRIAL_LIST_PRESETS]);
    vfree(TrialMenuPresetSettings);
    for (i = 0; i < 3; i++) {
        FreeModelInstance(TrialMenuPreviewModels[i]);
        vfree(TrialMenuPreviewModelData[i]);
        SetupMotionManager(&TrialMenuPreviewMotions[i], 0, 0);
        TrialMenuPreviewModels[i] = 0;
        TrialMenuPreviewModelData[i] = 0;
    }
    LoadTrialMenuMotion(-1, -1);
}
