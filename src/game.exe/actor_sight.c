#include "actor_ai.h"

int abs(int value);

int CheckActorSight(Actor *actor)
{
    VECTOR delta, player_delta;
    /* Unaccessed retail storage at SP+0x30..0x3f. Original type and
     * purpose are unknown. The ray origin follows at SP+0x40. */
    unsigned char unused_stack[16];
    VECTOR position;
    SVECTOR step;
    Actor *target;
    ActorThinking *thinking;
    short crouched;
    int height, vertical_limit, count, result;

    position = *actor->position;
    thinking = &actor->thinking;
    if (!actor->target)
        return ACTOR_SIGHT_UNCHANGED;
    target = actor->target;

    delta.vx = target->position->vx - position.vx;
    delta.vy = target->position->vy - position.vy;
    delta.vz = target->position->vz - position.vz;
    if (abs(delta.vx) >= ACTOR_SIGHT_AXIS_LIMIT || abs(delta.vz) >= ACTOR_SIGHT_AXIS_LIMIT)
        thinking->target_distance = 0x7fffffff;
    else
        thinking->target_distance = SquareRoot0(delta.vx * delta.vx +
                                    delta.vy * delta.vy + delta.vz * delta.vz);
    thinking->target_angle = GetDirection(delta.vx, delta.vz, actor->rotation->vy);
    ActorFacingAngle = abs(thinking->target_angle);
    player_delta.vx = actor->position->vx - PlayerActor->position->vx;
    player_delta.vy = actor->position->vy - PlayerActor->position->vy;
    player_delta.vz = actor->position->vz - PlayerActor->position->vz;
    thinking->player_angle = GetDirection(player_delta.vx, player_delta.vz, PlayerActor->rotation->vy);
    /* Distance and both angles refresh every call; visibility tests are
     * staggered by actor ID. Keep the global CurrentActor checks below even
     * when the caller supplies a copied actor for a different target. */
    if ((GameTick + thinking->id) & (ACTOR_SIGHT_SCAN_PERIOD - 1))
        return ACTOR_SIGHT_UNCHANGED;
    if (CurrentActor->state == ACTOR_STATE_LEDGE || target->motion.action == ACTOR_ACTION_GRAPPLE_PULL ||
        target->motion.action == ACTOR_ACTION_LEDGE_CATCH ||
        (target->motion.action == ACTOR_ACTION_FALL && delta.vy > 0))
        return ACTOR_SIGHT_UNCHANGED;

    crouched = target->state == ACTOR_STATE_CROUCH || target->state == ACTOR_STATE_WALL;
    if (target->state == ACTOR_STATE_LEDGE && delta.vy >= 0)
        return ACTOR_SIGHT_LOST;
    vertical_limit = thinking->target_distance * 3 / 5;
    if ((CurrentActor->weapon->kind >> WEAPON_CATEGORY_SHIFT) != WEAPON_CATEGORY_RANGED)
    {
        if (abs(delta.vy) >= vertical_limit)
            return ACTOR_SIGHT_LOST;
        if (abs(delta.vy) <= vertical_limit && delta.vy < -3500)
            return ACTOR_SIGHT_LOST;
    }
    if (thinking->target_distance >= ActorSightRanges[crouched].forget)
        return ACTOR_SIGHT_LOST;
    if (ActorFacingAngle < ACTOR_SIGHT_STANDING_HALF_ANGLE)
    {
        if (ActorFacingAngle >= ACTOR_SIGHT_CROUCHING_HALF_ANGLE && crouched)
            return ACTOR_SIGHT_UNSEEN;
        if (target->motion.action == ACTOR_ACTION_WATER_HIDE && actor->state != ACTOR_STATE_WATER)
            return ACTOR_SIGHT_LOST;
        ActorSightRanges[ACTOR_SIGHT_STANDING].notice = actor->sight_range;
        ActorSightRanges[ACTOR_SIGHT_CROUCHING].notice = ActorSightRanges[ACTOR_SIGHT_STANDING].notice * 7 / 10;
        if (crouched && (short)FindNearbyCollision(0, 0) != -1)
        {
            ActorSightRanges[ACTOR_SIGHT_STANDING].notice >>= 1;
            ActorSightRanges[ACTOR_SIGHT_CROUCHING].notice >>= 1;
        }
        if (thinking->target_distance >= ActorSightRanges[crouched].notice)
            return ACTOR_SIGHT_UNSEEN;

        position.vy -= (short)actor->height;
        if (target->flags & ACTOR_IN_WATER)
        {
            if (target->state != ACTOR_STATE_WATER || target->motion.action == ACTOR_ACTION_WATER_WADE_FORWARD ||
                target->motion.action == ACTOR_ACTION_WATER_WADE_BACKWARD)
                height = 1300;
            else
                height = 0;
        }
        else if (target->state == ACTOR_STATE_CROUCH)
            height = (short)actor->target->height >> 2;
        else
            height = (short)actor->target->height;
        delta.vy = target->position->vy - height - position.vy;
        step.vx = delta.vx;
        step.vy = delta.vy;
        step.vz = delta.vz;
        count = 1;
        /* Narrow before halving, retaining the original signed short ray. */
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
            return ACTOR_SIGHT_LOST;
        if (ConcealmentMode < CONCEALMENT_RESURRECTING && (ConcealmentMode < CONCEALMENT_INVISIBLE || (CurrentActor->kind & 0xe0) == 0xe0))
            actor->destination = *actor->target->position;
        if ((CurrentActor->weapon->kind >> WEAPON_CATEGORY_SHIFT) != WEAPON_CATEGORY_RANGED)
        {
            result = thinking->target_distance < ActorSightRanges[crouched].recognize ?
                     ACTOR_SIGHT_RECOGNIZED : ACTOR_SIGHT_NOTICED;
        }
        else
        {
            result = SquareRoot0(delta.vx * delta.vx + delta.vz * delta.vz) <
                     ActorSightRanges[crouched].recognize - 1500 ?
                     ACTOR_SIGHT_RECOGNIZED : ACTOR_SIGHT_NOTICED;
        }
        return result;
    }
    return ACTOR_SIGHT_UNSEEN;
}
