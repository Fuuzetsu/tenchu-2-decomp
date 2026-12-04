#include "hud.h"

#include "../shared/hud_number.inc"

void ShowActorHealth(Actor *actor)
{
    int i;

    /* An existing entry keeps its original lifetime. */
    for (i = 0; i < HUD_TRACKED_ACTOR_COUNT; i++) {
        if (HudTrackedActors[i] == actor)
            return;
    }
    for (i = 0; i < HUD_TRACKED_ACTOR_COUNT; i++) {
        if (!HudTrackedActors[i])
            break;
    }
    if (i != HUD_TRACKED_ACTOR_COUNT) {
        HudTrackedActors[i] = actor;
        HudHealthTimers[i] = HUD_HEALTH_LIFETIME;
    }
}
