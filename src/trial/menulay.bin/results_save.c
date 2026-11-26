#include "trial_menu.h"
#include "save_state.h"

int UpdateTrialProgressSave(void);

/* Card missions save back through their file page; presets save progression. */
int UpdateTrialResultsSave(void)
{
    int page = TRIAL_MENU_RESULTS_SAVE;

    if (TrialMenuSelectedPath) {
        if (UpdateTrialMissionSaveList(TRIAL_SAVE_LIST_OVERWRITE) == TRIAL_MENU_RETURN_CALLER)
            page = TRIAL_MENU_PLAY_LIST;
    } else if (SaveState->save_enabled) {
        if (UpdateTrialProgressSave() == TRIAL_MENU_RETURN_CALLER)
            page = TRIAL_MENU_PLAY_LIST;
    } else
        page = TRIAL_MENU_PLAY_LIST;
    return page;
}
