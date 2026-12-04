#include "actor_control.h"
#include "actor_ai.h"

int rand(void);

void SpawnCurrentActorSplash(short mode)
{
    VECTOR position;

    position.vx = CurrentActorPosition->vx;
    position.vy = CurrentWaterDepth == WATER_NONE ? CurrentActor->terrain.floor : CurrentWaterSurface;
    position.vz = CurrentActorPosition->vz;
    switch (mode)
    {
    case ACTOR_SPLASH_SMALL:
    case ACTOR_SPLASH_LARGE:
        PlayActorVoice(CurrentActor, ACTOR_SOUND_SPLASH);
        SpawnWaterSplash(&position, mode == ACTOR_SPLASH_SMALL ? 1024 : 2048);
        if (CurrentActor == PlayerActor && CurrentActorMotion->action != ACTOR_ACTION_WATER_JUMP_OUT)
            SetActorAlert(ACTOR_ALERT_HALF_DURATION);
        break;
    case ACTOR_SPLASH_MOVE_RIPPLE:
        PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_MOVE);
        /* Fall through to the surface ripple. */
    case ACTOR_SPLASH_RIPPLE:
        SpawnWaterRipple(&position, rand() % 20 + 40);
        break;
    case ACTOR_SPLASH_FOOTSTEP:
        SpawnWaterSplash(&position, 0);
        if (rand() % 10 == 0)
            SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
        PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_STEP);
        break;
    case ACTOR_SPLASH_BUBBLES:
        position = *GetModelWorldPoint(&CurrentActor->model->parts[2].coord, 0);
        SpawnMovementTrail(&position, 0, MOVEMENT_TRAIL_BUBBLES);
        PlayActorVoice(CurrentActor, ACTOR_SOUND_UNDERWATER_BUBBLES);
        break;
    }
}
