#include "actor_control.h"

void RecordActorDefeat(Actor *victim, Actor *killer)
{
    switch (victim->kind & ACTOR_KIND_GROUP_MASK)
    {
    case ACTOR_KIND_GROUP_ANIMAL:
        return;
    case 0x10:
    case ACTOR_KIND_GROUP_CIVILIAN:
        if (killer != PlayerActor)
            return;
        if (killer->kind == ACTOR_KIND_TATSUMARU && CurrentMap >= GAME_MAP_LABOR_SHORTAGE)
            MissionStats->combat_kills++;
        else
            MissionStats->innocents++;
        break;
    default:
        if (victim != PlayerActor)
        {
            MissionStats->killed++;
            if (killer == PlayerActor)
            {
                if (victim->flags & ACTOR_WEAPON_DRAWN)
                    MissionStats->combat_kills++;
                else
                {
                    MissionStats->stealth_kills++;
                    ConcealmentMode = CONCEALMENT_NONE;
                }
            }
        }
        break;
    }
}
