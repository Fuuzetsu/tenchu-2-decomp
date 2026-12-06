#include "actor_ai.h"

int abs(int value);

/* Each eligible corpse call advances one observer candidate. Notification
 * changes the alert and observer state; the return value remains zero. */
int NoticeCurrentActorCorpse(void)
{
    VECTOR delta, position;
    SVECTOR step;
    Actor *observer;
    ActorThinking *thinking;
    int distance, count, vertical_limit;
    short result = 0;

    if (CurrentActor->motion.loop != MOTION_LOOP_CORPSE)
        return result;
    if (
#if !TRIAL_ACTOR_CONTROLS
        (unsigned)(CurrentActor->kind - 0x6a) < 5 ||
#endif
        (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == 0x10 || (CurrentActor->flags & ACTOR_ALERT_MARKER))
        return result;
    /* One global, signed-short cursor is shared by all corpses. Preserve the
     * increment/narrowing before modulo and the unchecked actor count. */
    CorpseObserverIndex++;
    observer = Actors[(short)(CorpseObserverIndex % ActorCount)];
    CorpseObserverIndex %= ActorCount;
    if ((observer->flags & (ACTOR_AWARENESS_MASK | ACTOR_SUSPENDED)) || observer->state == ACTOR_STATE_DEATH ||
        observer->state == ACTOR_STATE_HURT ||
        observer->motion.action == ACTOR_ACTION_SLEEP || observer == CurrentActor || observer == PlayerActor ||
#if !TRIAL_ACTOR_CONTROLS
        (unsigned)(observer->kind - 0x6a) < 5 ||
#endif
        (observer->kind & ACTOR_KIND_GROUP_MASK) == 0x10 ||
        GameDifficulty == GAME_DIFFICULTY_EASY)
        return result;
    delta.vx = CurrentActor->position->vx - observer->position->vx;
    delta.vy = CurrentActor->position->vy - observer->position->vy;
    delta.vz = CurrentActor->position->vz - observer->position->vz;
    if (abs(GetDirection(delta.vx, delta.vz, observer->rotation->vy)) >= ACTOR_SIGHT_STANDING_HALF_ANGLE)
        return result;
    if (abs(delta.vx) >= ACTOR_SIGHT_AXIS_LIMIT || abs(delta.vz) >= ACTOR_SIGHT_AXIS_LIMIT)
        distance = 0x7fffffff;
    else
        distance = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy + delta.vz * delta.vz);
    if (distance > ActorSightRanges[ACTOR_SIGHT_STANDING].notice)
        return result;
    vertical_limit = distance * 3 / 5;
    if (abs(delta.vy) >= vertical_limit)
        return result;
    position = *observer->position;
    position.vy -= (short)observer->height >> 1;
    delta.vy = CurrentActor->position->vy - position.vy;
    step.vx = delta.vx;
    step.vy = delta.vy;
    step.vz = delta.vz;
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
        return result;
    SetActorAlert(ACTOR_ALERT_FULL_DURATION);
    PlayActorVoice(observer, ACTOR_VOICE_SUSPICIOUS);
    CurrentActor->flags |= ACTOR_ALERT_MARKER;
    observer->flags = (observer->flags & ~ACTOR_AWARENESS_MASK) |
                      ACTOR_AWARENESS_SUSPICIOUS | ACTOR_ALERT_MARKER;
    observer->thinking.chase_offset = *CurrentActor->position;
    thinking = &observer->thinking;
    observer->thinking.input_ticks = thinking->pause_ticks = thinking->behavior = thinking->phase = 0;
    observer->thinking.idle_wait = 0;
    return result;
}
