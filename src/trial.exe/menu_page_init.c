#include "trial_menu.h"

void InitTrialMenuPage(int page)
{
    switch (page) {
    case 0:
        TrialMenuPageBackground = GetTrialMenuBackground(16);
        TrialMenuInitializePage = 1;
        break;
    case 1:
    case 4:
        TrialMenuPageBackground = GetTrialMenuBackground(16);
        break;
    case 6:
        TrialMenuInitializePage = 1;
        break;
    case 2:
        TrialMenuRefreshPage = 1;
        break;
    }
}
