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
        (CurrentActor->kind & 0xf0) == 0x10 || (CurrentActor->flags & ACTOR_ALERT_MARKER))
        return result;
    CorpseObserverIndex++;
    observer = Actors[(short)(CorpseObserverIndex % ActorCount)];
    CorpseObserverIndex %= ActorCount;
    if ((observer->flags & (ACTOR_AWARENESS_MASK | ACTOR_SUSPENDED)) || observer->state == ACTOR_STATE_DEATH ||
        observer->state == ACTOR_STATE_HURT ||
        observer->motion.action == ACTOR_ACTION_SLEEP || observer == CurrentActor || observer == PlayerActor ||
#if !TRIAL_ACTOR_CONTROLS
        (unsigned)(observer->kind - 0x6a) < 5 ||
#endif
        (observer->kind & 0xf0) == 0x10 ||
        GameDifficulty == 3)
        return result;
    delta.vx = CurrentActor->position->vx - observer->position->vx;
    delta.vy = CurrentActor->position->vy - observer->position->vy;
    delta.vz = CurrentActor->position->vz - observer->position->vz;
    if (abs(GetDirection(delta.vx, delta.vz, observer->rotation->vy)) >= 700)
        return result;
    if (abs(delta.vx) >= 32767 || abs(delta.vz) >= 32767)
        distance = 0x7fffffff;
    else
        distance = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy + delta.vz * delta.vz);
    if (distance > ActorSightRanges[0].notice)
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
    while (abs(step.vx) > 100 || abs(step.vy) > 100 || abs(step.vz) > 100)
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
    PlayActorVoice(observer, 7);
    CurrentActor->flags |= ACTOR_ALERT_MARKER;
    observer->flags = (observer->flags & ~ACTOR_AWARENESS_MASK) |
                      ACTOR_AWARENESS_SUSPICIOUS | ACTOR_ALERT_MARKER;
    observer->thinking.chase_offset = *CurrentActor->position;
    thinking = &observer->thinking;
    observer->thinking.input_ticks = thinking->pause_ticks = thinking->behavior = thinking->phase = 0;
    observer->thinking.idle_wait = 0;
    return result;
}
