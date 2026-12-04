#include "trial_menu.h"

/* The two card lists have not been scanned at startup. */
short TrialMenuMissionCounts[TRIAL_LIST_COUNT] = {
    0, 0, TRIAL_LIST_UNSCANNED, TRIAL_LIST_UNSCANNED
};
