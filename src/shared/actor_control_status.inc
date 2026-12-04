#include "actor_ai.h"
#include "actor_damage.h"
#include "audio.h"
#include "map_model.h"

int rand(void);

short UpdateCurrentActorStatus(void)
{
    short previous = CurrentAction;
    short result = ACTOR_STATUS_NONE;

    if (CurrentActor == PlayerActor && CurrentActor->thinking.functions[0] == IgnoreActorInput)
        return ACTOR_STATUS_NONE;
    if (CurrentActor->flags & ACTOR_BURNING)
    {
        CurrentAction = ACTOR_ACTION_HURT_IRRITANT;
        CurrentActionSpeed = 1;
        result = ACTOR_STATUS_BURNING;
    }
    else if ((CurrentActor->flags & ACTOR_POISONED) && CurrentActorMotion->count == 1)
    {
        if (CurrentActorMotion->loop < 1 && CurrentActor->state != ACTOR_STATE_ATTACK)
            return ACTOR_STATUS_NONE;
        if (rand() % 10 <= CurrentActor->skill)
            CurrentActor->flags &= ~ACTOR_POISONED;
        /* Recovery clears later poison ticks, but this tick still hurts. */
        CurrentActor->health -= 5;
        if (CurrentActor->health <= 0)
        {
            CurrentAction = ACTOR_ACTION_DEATH_POISON;
            CurrentActor->health = 0;
            CurrentActionSpeed = 1;
            RecordActorDefeat(CurrentActor, 0);
            if (CurrentActor == PlayerActor
#if !TRIAL_ACTOR_CONTROLS
                && !MapStreamingBusy
#endif
            )
            {
                LoadXaArchive(DamageDeathMusicPath, MissionMusicTracks);
                PlayXaTrack(CurrentActor->kind * 2 + 14);
            }
            else
                PlayActorVoice(CurrentActor, ACTOR_VOICE_DEATH);
        }
        else
        {
            CurrentAction = ACTOR_ACTION_HURT_POISON;
            CurrentActionSpeed = 1;
        }
        result = ACTOR_STATUS_POISONED;
        if (CurrentActor != PlayerActor)
            ShowActorHealth(CurrentActor);
    }
    else if ((CurrentActor->flags & ACTOR_CONFUSED) && rand() % 3 == 0)
    {
        if (!(rand() & 1))
            CurrentActor->flags &= ~ACTOR_CONFUSED;
        else
            result = ACTOR_STATUS_CONFUSED;
        CurrentAction = ACTOR_ACTION_HURT_CONFUSION;
        CurrentActionSpeed = 1;
    }
    if (previous != CurrentAction)
    {
        RumbleActor(CurrentActor, 4, 1);
        if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == 0xe0 ||
            (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == 0xf0)
            CurrentActor->flags &= ~ACTOR_STATUS_MASK;
        if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL ||
            CurrentActor->kind == ACTOR_KIND_TIGER || CurrentActor->kind == ACTOR_KIND_NINJA_DOG)
        {
            if (CurrentActor->health == 0)
            {
                if (CurrentActor->terrain.material & TERRAIN_CLASS_MASK)
                {
                    CurrentAction = ACTOR_ACTION_DEATH_ANIMAL_WATER;
                    CurrentActionSpeed = 1;
                }
                else
                {
                    CurrentAction = ACTOR_ACTION_DEATH_NORMAL;
                    CurrentActionSpeed = 1;
                }
            }
            else
            {
                CurrentAction = ACTOR_ACTION_HURT_FRONT;
                CurrentActionSpeed = 1;
            }
            CurrentActor->flags &= ~ACTOR_STATUS_MASK;
        }
    }
    return result;
}
