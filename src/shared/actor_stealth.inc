#include "actor_damage.h"

short IsActorStealthVulnerable(Actor *actor)
{
    switch (actor->kind & ACTOR_KIND_GROUP_MASK)
    {
    case 0:
    case 0x10:
    case ACTOR_KIND_GROUP_CIVILIAN:
#if !TRIAL_ACTOR_CONTROLS
    case 0xe0:
    case 0xf0:
#endif
        return 0;
    }
    if (actor->health <= 0 || (actor->flags & ACTOR_WEAPON_DRAWN))
        return 0;
    return 1;
}
