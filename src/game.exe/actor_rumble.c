#include "actor_control.h"

void RumbleActor(Actor *actor, short strength, short duration)
{
    if (actor == PlayerActor)
    {
        strength *= 63;
        duration *= 5;
        SetPadVibration(0, strength > 127, strength, duration);
    }
}
