#include "actor_control.h"

enum { RUMBLE_STRENGTH_STEP = 63, RUMBLE_DURATION_STEP = 5 };

void RumbleActor(Actor *actor, short strength, short duration)
{
    if (actor == PlayerActor)
    {
        /* Narrow both products to short before choosing the motor settings. */
        strength *= RUMBLE_STRENGTH_STEP;
        duration *= RUMBLE_DURATION_STEP;
        SetPadVibration(0, strength > 127, strength, duration);
    }
}
