#include "actor_ai.h"

/* Frame, saved-register and branch scheduling differences remain; see PLAN.md. */

int abs(int value);

int NoticeCurrentActorCorpse(void)
{
    VECTOR delta, position;
    SVECTOR step;
    Actor *observer;
    ActorThinking *thinking;
    int distance, count;

    if (CurrentActor->motion.loop != -32768)
        return 0;
    if ((unsigned)(CurrentActor->kind - 0x6a) < 5 ||
        (CurrentActor->kind & 0xf0) == 0x10 || (CurrentActor->flags & ACTOR_ALERT_MARKER))
        return 0;
    CorpseObserverIndex++;
    observer = Actors[(short)(CorpseObserverIndex % ActorCount)];
    CorpseObserverIndex %= ActorCount;
    if ((observer->flags & (ACTOR_AWARENESS_MASK | ACTOR_SUSPENDED)) || observer->state == ACTOR_STATE_DEATH ||
        observer->state == ACTOR_STATE_HURT ||
        observer->motion.action == 0x70c || observer == CurrentActor || observer == PlayerActor ||
        (unsigned)(observer->kind - 0x6a) < 5 || (observer->kind & 0xf0) == 0x10 ||
        GameDifficulty == 3)
        return 0;
    delta.vx = CurrentActor->position->vx - observer->position->vx;
    delta.vy = CurrentActor->position->vy - observer->position->vy;
    delta.vz = CurrentActor->position->vz - observer->position->vz;
    if (abs(GetDirection(delta.vx, delta.vz, observer->rotation->vy)) >= 700)
        return 0;
    if (abs(delta.vx) >= 32767 || abs(delta.vz) >= 32767)
        distance = 0x7fffffff;
    else
        distance = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy + delta.vz * delta.vz);
    if (distance > ActorSightRanges[0].notice || abs(delta.vy) >= distance * 3 / 5)
        return 0;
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
        return 0;
    SetActorAlert(ACTOR_ALERT_FULL_DURATION);
    PlayActorVoice(observer, 7);
    CurrentActor->flags |= ACTOR_ALERT_MARKER;
    observer->flags = (observer->flags & ~ACTOR_AWARENESS_MASK) |
                      ACTOR_AWARENESS_SUSPICIOUS | ACTOR_ALERT_MARKER;
    observer->thinking.chase_offset = *CurrentActor->position;
    thinking = &observer->thinking;
    observer->thinking.input_ticks = thinking->pause_ticks = thinking->behavior = thinking->phase = 0;
    observer->thinking.idle_wait = 0;
    return 0;
}
