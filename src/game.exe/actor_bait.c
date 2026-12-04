#include "actor_ai.h"

int abs(int value);

enum {
    BAIT_ARRIVAL_RANGE = 300,
    BAIT_NEAR_RANGE = 4000,
    BAIT_NEAR_HEIGHT_LIMIT = 2000,
    BAIT_SIGHT_HEIGHT_LIMIT = 5000
};

short ThinkActorBait(void)
{
    VECTOR position;
    SVECTOR step;
    short input;
    short skip;
    int x, y, z, distance, vertical_limit, count, index;
    short crouched;
    ActorPlacement *placement;

    skip = 0;
    input = 0;
    position = *CurrentActorPosition;
    if (ActorAlertTimer)
    {
        RestoreActorIdleThinking(CurrentActor);
        CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
            CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
        CurrentActorThinking->idle_wait = 0;
        ActorVisibility = ACTOR_SIGHT_NOTICED;
        return 0;
    }
    if (!CurrentActor->thinking.bait)
        return ThinkActorLookAround();
    ActorVisibility = ACTOR_SIGHT_UNSEEN;
    if (!((GameTick + CurrentActorThinking->id) & (ACTOR_SIGHT_SCAN_PERIOD - 1)))
    {
        x = PlayerActor->position->vx - CurrentActorPosition->vx;
        z = PlayerActor->position->vz - CurrentActorPosition->vz;
        y = PlayerActor->position->vy - CurrentActorPosition->vy;
        distance = SquareRoot0(x * x + z * z);
        ActorFacingAngle = abs(GetDirection(x, z, CurrentActorRotation->vy));
        crouched = PlayerActor->state == ACTOR_STATE_CROUCH || PlayerActor->state == ACTOR_STATE_WALL;
        vertical_limit = distance * 3 / 5;
        if (ConcealmentMode)
        {
            ActorVisibility = ACTOR_SIGHT_LOST;
            skip = 1;
        }
        else if (PlayerActor->motion.action == ACTOR_ACTION_GRAPPLE_PULL ||
                 PlayerActor->motion.action == ACTOR_ACTION_LEDGE_CATCH)
        {
            ActorVisibility = ACTOR_SIGHT_UNCHANGED;
            skip = 1;
        }
        else if (PlayerActor->motion.action == ACTOR_ACTION_FALL && y > 0)
        {
            ActorVisibility = ACTOR_SIGHT_UNCHANGED;
            skip = 1;
        }
        else if (PlayerActor->state == ACTOR_STATE_LEDGE && y >= 0)
        {
            ActorVisibility = ACTOR_SIGHT_LOST;
            skip = 1;
        }
        else if (abs(y) >= vertical_limit ||
                 abs(y) > BAIT_SIGHT_HEIGHT_LIMIT - 1 ||
                 distance >= ActorSightRanges[crouched].forget ||
                 ActorFacingAngle >= ACTOR_SIGHT_STANDING_HALF_ANGLE ||
                 (ActorFacingAngle >= ACTOR_SIGHT_CROUCHING_HALF_ANGLE && crouched))
        {
            ActorVisibility = ACTOR_SIGHT_LOST;
            skip = 1;
        }
        else if (PlayerActor->motion.action == ACTOR_ACTION_WATER_HIDE &&
                 CurrentActor->state != ACTOR_STATE_WATER)
        {
            ActorVisibility = ACTOR_SIGHT_LOST;
            skip = 1;
        }
        if (!skip)
        {
            ActorSightRanges[ACTOR_SIGHT_STANDING].notice = CurrentActor->sight_range;
            ActorSightRanges[ACTOR_SIGHT_CROUCHING].notice = CurrentActor->sight_range * 7 / 10;
            if (distance < ActorSightRanges[crouched].notice)
            {
                position.vy += 400 - (short)CurrentActor->height;
                y += (short)CurrentActor->height - (short)PlayerActor->height;
                if (PlayerActor->state == ACTOR_STATE_CROUCH)
                    y += (short)PlayerActor->height >> 1;
                step.vx = x;
                step.vy = y;
                step.vz = z;
                count = 1;
                while (abs(step.vx) > ACTOR_SIGHT_RAY_MAX_STEP ||
                       abs(step.vy) > ACTOR_SIGHT_RAY_MAX_STEP ||
                       abs(step.vz) > ACTOR_SIGHT_RAY_MAX_STEP)
                {
                    count <<= 1;
                    step.vx >>= 1;
                    step.vy >>= 1;
                    step.vz >>= 1;
                }
                TerrainCurrentNode = 0;
                if (TraceTerrainRay(&position, &step, count))
                {
                    ActorVisibility = ACTOR_SIGHT_LOST;
                    return input;
                }
                CurrentActor->destination = *PlayerActor->position;
                if (distance < ActorSightRanges[crouched].recognize)
                {
                    placement = &ActorPlacements[CurrentActorThinking->id];
                    for (index = 0; (placement->thinking & ACTOR_THINK_IDLE_MASK) != ActorThinkingRegistrations[index].code; index++)
                        ;
                    CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE] = ActorThinkingRegistrations[index].function;
                    CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                        CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
                    CurrentActorThinking->idle_wait = 0;
                    CurrentActorThinking->bait = 0;
                    CurrentActor->target = PlayerActor;
                    ActorVisibility = ACTOR_SIGHT_RECOGNIZED;
                    return input;
                }
            }
        }
    }
    x = CurrentActorThinking->bait->vx - CurrentActorPosition->vx;
    z = CurrentActorThinking->bait->vz - CurrentActorPosition->vz;
    distance = SquareRoot0(x * x + z * z);
    if (distance < BAIT_ARRIVAL_RANGE)
        return 0;
    if (distance < BAIT_NEAR_RANGE &&
        abs(CurrentActorThinking->bait->vy - CurrentActorPosition->vy) > BAIT_NEAR_HEIGHT_LIMIT)
        return ThinkActorLookAround();
    return GetActorMovementInput(x, z);
}
