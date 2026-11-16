#include "actor_ai.h"

ActorThinkingRegistration ActorThinkingRegistrations[17] = {
    {0x0000, IgnoreActorInput},
    {0x0001, ReadCurrentActorPad1},
    {0x0002, ReadCurrentActorPad2},
    {0x0003, ThinkActorLookAround},
    {0x0004, ThinkActorWander},
    {0x0005, ThinkActorStationary},
    {0x0006, ThinkActorSleep},
    {0x0008, ThinkActorPatrol},
    {0x0010, ThinkActorWatch},
    {0x0020, ThinkActorInvestigate},
    {0x0100, ThinkActorCombat},
    {0x0200, ThinkActorApproach},
    {0x0300, ThinkActorGuardHome},
    {0x0400, ThinkActorFlank},
    {0x0500, ThinkActorFlee},
    {0x1000, ThinkActorWait},
    {0x2000, ThinkActorPursue}
};

ActorThinkingFunction ActorCombatPrograms[6] = {
    ThinkActorUnarmed,
    ThinkActorBlade,
    ThinkActorHeavy,
    ThinkActorHeavy,
    ThinkActorRanged,
    ThinkActorBlade
};

int ActorCombatProbabilities[4] = {256, 192, 96, 64};

short ActorCombatRanges[2][5] = {
    {3000, 3500, 4000, 0, 20000},
    {2000, 2250, 2500, 0, 14000}
};
