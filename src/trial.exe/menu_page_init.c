#include "trial_menu.h"

void InitTrialMenuPage(int page)
{
    switch (page) {
    case TRIAL_MENU_TITLE:
        TrialMenuPageBackground = GetTrialMenuBackground(16);
        TrialMenuInitializePage = 1;
        break;
    case TRIAL_MENU_PLAY_LIST:
    case TRIAL_MENU_EDIT_LIST:
        TrialMenuPageBackground = GetTrialMenuBackground(16);
        break;
    case TRIAL_MENU_NAME_ENTRY:
        TrialMenuInitializePage = 1;
        break;
    case TRIAL_MENU_BRIEFING:
        TrialMenuRefreshPage = 1;
        break;
    }
}
