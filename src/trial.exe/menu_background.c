#include "trial_menu.h"

GsBG *GetTrialMenuBackground(int index)
{
    if (!TrialMenuBackground)
        TrialMenuBackground = CreateBackground(&TrialMenuImages[index]);
    return TrialMenuBackground;
}
