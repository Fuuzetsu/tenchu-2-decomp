#include "actor_control.h"
#include "actor_ai.h"

int rand(void);

void SpawnCurrentActorSplash(short mode)
{
    VECTOR position;

    position.vx = CurrentActorPosition->vx;
    position.vy = CurrentWaterDepth == -1 ? CurrentActor->terrain.floor : CurrentWaterSurface;
    position.vz = CurrentActorPosition->vz;
    switch (mode)
    {
    case 0:
    case 1:
        PlayActorVoice(CurrentActor, ACTOR_SOUND_SPLASH);
        SpawnWaterSplash(&position, mode == 0 ? 1024 : 2048);
        if (CurrentActor == PlayerActor && CurrentActorMotion->action != ACTOR_ACTION_WATER_JUMP_OUT)
            SetActorAlert(ACTOR_ALERT_HALF_DURATION);
        break;
    case 2:
        PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_MOVE);
        /* Fall through to the surface ripple. */
    case 3:
        SpawnWaterRipple(&position, rand() % 20 + 40);
        break;
    case 4:
        SpawnWaterSplash(&position, 0);
        if (rand() % 10 == 0)
            SpawnCurrentActorSplash(3);
        PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_STEP);
        break;
    case 5:
        position = *GetModelWorldPoint(&CurrentActor->model->parts[2].coord, 0);
        SpawnMovementTrail(&position, 0, MOVEMENT_TRAIL_BUBBLES);
        PlayActorVoice(CurrentActor, ACTOR_SOUND_UNDERWATER_BUBBLES);
        break;
    }
}
