#include "trial_mission.h"
#include "trial_editor.h"
#include "memory.h"

void FreeTrialActorPatrols(void)
{
    int i;

    for (i = 1; i < ActorCount; i++) {
        if (Actors[i]->thinking.patrol.points != 0)
            vfree(Actors[i]->thinking.patrol.points);
    }
}

void CountTrialRemainingEnemies(short force)
{
    int i;
    Actor *actor;

    /* The zero remainder skips the scan in retail, not the other nine ticks. */
    if (!force && GameTick % 10 == 0)
        return;
    TrialRemainingEnemies = 0;
    for (i = 1; i < ActorCount; i++) {
        actor = Actors[i];
        if ((actor->kind & ACTOR_KIND_GROUP_MASK) == 0x10)
            continue;
        if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_REACH &&
            actor->kind == TRIAL_PLACEMENT_SHIUNSAI)
            continue;
        if ((actor->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_CIVILIAN && actor->health > 0)
            TrialRemainingEnemies++;
    }
}

void StopTrialActorThinking(void)
{
    int i;

    PlayerActor->thinking.functions[ACTOR_AWARENESS_IDLE] = IgnoreActorInput;
    for (i = 0; i < ActorCount; i++) {
        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
        Actors[i]->thinking.functions[ACTOR_AWARENESS_IDLE] = IgnoreActorInput;
    }
}
