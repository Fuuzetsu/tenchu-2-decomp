#include "actor_ai.h"

ActorThinkingRegistration ActorThinkingRegistrations[17] = {
    {ACTOR_THINK_IGNORE, IgnoreActorInput},
    {ACTOR_THINK_PAD1, ReadCurrentActorPad1},
    {ACTOR_THINK_PAD2, ReadCurrentActorPad2},
    {ACTOR_THINK_LOOK_AROUND, ThinkActorLookAround},
    {ACTOR_THINK_WANDER, ThinkActorWander},
    {ACTOR_THINK_STATIONARY, ThinkActorStationary},
    {ACTOR_THINK_SLEEP, ThinkActorSleep},
    {ACTOR_THINK_PATROL, ThinkActorPatrol},
    {ACTOR_THINK_WATCH, ThinkActorWatch},
    {ACTOR_THINK_INVESTIGATE, ThinkActorInvestigate},
    {ACTOR_THINK_COMBAT, ThinkActorCombat},
    {ACTOR_THINK_APPROACH, ThinkActorApproach},
    {ACTOR_THINK_GUARD_HOME, ThinkActorGuardHome},
    {ACTOR_THINK_FLANK, ThinkActorFlank},
    {ACTOR_THINK_FLEE, ThinkActorFlee},
    {ACTOR_THINK_WAIT, ThinkActorWait},
    {ACTOR_THINK_PURSUE, ThinkActorPursue}
};
