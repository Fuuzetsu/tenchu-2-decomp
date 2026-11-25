#include "trial_menu.h"

GsSPRITE *GetTrialMenuSprite(int index)
{
    if (!TrialMenuSprites[index])
        TrialMenuSprites[index] = CreateSprite(&TrialMenuImages[index]);
    return TrialMenuSprites[index];
}
