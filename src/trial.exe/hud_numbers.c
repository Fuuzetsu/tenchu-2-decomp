#include "hud.h"

#include "../shared/hud_number.inc"

void ShowActorHealth(Actor *actor)
{
    int i;

    for (i = 0; i < 5; i++) {
        if (HudTrackedActors[i] == actor)
            return;
    }
    for (i = 0; i < 5; i++) {
        if (!HudTrackedActors[i])
            break;
    }
    if (i != 5) {
        HudTrackedActors[i] = actor;
        HudHealthTimers[i] = 300;
    }
}
