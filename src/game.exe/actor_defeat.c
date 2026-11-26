#include "actor_control.h"

void RecordActorDefeat(Actor *victim, Actor *killer)
{
    switch (victim->kind & 0xf0)
    {
    case 0x70:
        return;
    case 0x10:
    case 0x60:
        if (killer != PlayerActor)
            return;
        if (killer->kind == 2 && CurrentMap >= 12)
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
                    ConcealmentMode = 0;
                }
            }
        }
        break;
    }
}
