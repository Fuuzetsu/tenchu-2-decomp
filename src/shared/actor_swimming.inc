#include "actor_damage.h"
#include "item.h"
#include "model_draw.h"

int rand(void);

static inline void TurnSwimmer(int turn)
{
    SVECTOR *rotation = CurrentActorRotation;
    int yaw = rotation->vy;
    int turned;

    if (!(CurrentInput & PAD_RIGHT))
        turned = yaw - turn;
    else
        turned = yaw + turn;
    rotation->vy = turned;
    UpdateActorVelocity(1);
}

void ControlCurrentActorSwimming(void)
{
    SVECTOR offset, escape = ProjectionOrigin;
    int i, value;
    ModelPart *part;

    for (i = CurrentWaterDepth == WATER_SWIMMING ? 0 : 4; i < 4; i++)
    {
        value = GetTerrainHeight(CurrentActorPosition->vx + SwimProbeCorners[i][0] * 500,
            CurrentWaterSurface - 500, CurrentActorPosition->vz + SwimProbeCorners[i][1] * 500,
            TERRAIN_HEIGHT_UNCACHED);
        if (TerrainCurrentNode &&
            (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) != TERRAIN_WATER &&
            (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) != TERRAIN_SUBMERGED)
            value = TERRAIN_MISSING;
        if (value < CurrentActorPosition->vy || value == TERRAIN_MISSING)
            escape.pad |= 1 << i;
    }
    escape.vx = TerrainEscapeDirections[escape.pad][0] * 50;
    escape.vz = TerrainEscapeDirections[escape.pad][1] * 50;
    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_WATER_BASE))
    {
    case ACTOR_ACTION_WATER_WADE_FORWARD - ACTOR_ACTION_WATER_BASE:
    case ACTOR_ACTION_WATER_WADE_BACKWARD - ACTOR_ACTION_WATER_BASE:
        if (CurrentWaterDepth < WATER_WADING ||
            (CurrentAction == ACTOR_ACTION_WATER_WADE_FORWARD && !(CurrentInput & PAD_UP)) ||
            (CurrentAction == ACTOR_ACTION_WATER_WADE_BACKWARD && !(CurrentInput & PAD_DOWN)))
            RecoverCurrentActor();
        else if ((CurrentInput & PAD_ATTACK) && (~CurrentActor->pad.previous & PAD_ATTACK))
            StartCurrentActorAttack();
        else if (CurrentInput & PAD_JUMP)
            StartCurrentActorJump();
        else if (CurrentInput & (PAD_LEFT | PAD_RIGHT))
            TurnSwimmer(CurrentActor->turn);
        if (CurrentActorMotion->count == 0 || CurrentActorMotion->count == CurrentActorMotion->motion->time / 2)
            SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
        break;
    case ACTOR_ACTION_WATER_SURFACE - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_WATER_IDLE;
            CurrentActionSpeed = 1;
            CurrentActorRotation->vx = 0;
        }
        else if (CurrentActorMotion->count == 1)
            SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
        else if (rand() % 5 == 0)
        {
            SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
            CurrentActorRotation->vx /= 2;
        }
        break;
    case ACTOR_ACTION_WATER_SWIM_FORWARD - ACTOR_ACTION_WATER_BASE:
    {
        struct { int height, material; } banks[2];

        i = 750;
        GetMoveSpeed(&offset, i, 0, CurrentActorRotation->vy - 64);
        banks[0].height = GetTerrainHeight(CurrentActorPosition->vx + offset.vx,
            CurrentActorPosition->vy - i, CurrentActorPosition->vz + offset.vz, TERRAIN_HEIGHT_UNCACHED);
        banks[0].material = TerrainCurrentNode ?
            TerrainCurrentNode->material & TERRAIN_CLASS_MASK : -1;
        GetMoveSpeed(&offset, i, 0, CurrentActorRotation->vy + 64);
        banks[1].height = GetTerrainHeight(CurrentActorPosition->vx + offset.vx,
            CurrentActorPosition->vy - i, CurrentActorPosition->vz + offset.vz, TERRAIN_HEIGHT_UNCACHED);
        banks[1].material = TerrainCurrentNode ?
            TerrainCurrentNode->material & TERRAIN_CLASS_MASK : -1;
        if (banks[0].material == TERRAIN_GROUND && banks[0].height <= CurrentActorPosition->vy &&
            banks[1].material == TERRAIN_GROUND && banks[1].height <= CurrentActorPosition->vy)
        {
            CurrentAction = ACTOR_ACTION_WATER_CLIMB_OUT;
            CurrentActionSpeed = 1;
        }
        else if ((CurrentInput & PAD_JUMP) && CurrentWaterBottom - CurrentWaterSurface >= WATER_DIVE_MIN_DEPTH)
        {
            CurrentAction = ACTOR_ACTION_WATER_DIVE;
            CurrentActionSpeed = 1;
        }
        else if (!(CurrentInput & PAD_UP))
        {
            CurrentAction = ACTOR_ACTION_WATER_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & (PAD_LEFT | PAD_RIGHT))
            TurnSwimmer(CurrentActor->turn);
        if (escape.pad)
        {
            CurrentActorPosition->vx += escape.vx;
            CurrentActorPosition->vz += escape.vz;
        }
        if (CurrentActorMotion->count == 0)
            SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
        break;
    }
    case ACTOR_ACTION_WATER_IDLE - ACTOR_ACTION_WATER_BASE:
        if ((CurrentInput & PAD_CROUCH) && CurrentWaterBottom - CurrentWaterSurface >= WATER_WADING_MAX_DEPTH)
        {
            CurrentAction = ACTOR_ACTION_WATER_HIDE;
            CurrentActionSpeed = 1;
        }
        else if ((CurrentInput & PAD_JUMP) && CurrentWaterBottom - CurrentWaterSurface >= WATER_DIVE_MIN_DEPTH)
        {
            CurrentAction = ACTOR_ACTION_WATER_DIVE;
            CurrentActionSpeed = 1;
        }
        else if ((CurrentInput & PAD_USE_ITEM) && (~CurrentActor->pad.previous & PAD_USE_ITEM) &&
            CurrentActor == CameraActor && CurrentActor->selected == ITEM_GRAPPLE)
        {
            CurrentAction = ACTOR_ACTION_WATER_GRAPPLE_AIM;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_UP)
        {
            CurrentAction = ACTOR_ACTION_WATER_SWIM_FORWARD;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & (PAD_LEFT | PAD_RIGHT))
            TurnSwimmer(CurrentActor->turn);
        if (escape.pad)
        {
            CurrentActorPosition->vx += escape.vx;
            CurrentActorPosition->vz += escape.vz;
            CurrentInput = 0;
        }
#if TRIAL_ACTOR_CONTROLS
        if (CurrentInput & PAD_DOWN)
        {
            struct { int height, material; } banks[2];

            i = 750;
            GetMoveSpeed(&offset, i, 0, CurrentActorRotation->vy + 2048 - 64);
            banks[0].height = GetTerrainHeight(CurrentActorPosition->vx + offset.vx,
                CurrentActorPosition->vy - i, CurrentActorPosition->vz + offset.vz, TERRAIN_HEIGHT_UNCACHED);
            banks[0].material = TerrainCurrentNode ?
                TerrainCurrentNode->material & TERRAIN_CLASS_MASK : -1;
            GetMoveSpeed(&offset, i, 0, CurrentActorRotation->vy + 2048 + 64);
            banks[1].height = GetTerrainHeight(CurrentActorPosition->vx + offset.vx,
                CurrentActorPosition->vy - i, CurrentActorPosition->vz + offset.vz, TERRAIN_HEIGHT_UNCACHED);
            banks[1].material = TerrainCurrentNode ?
                TerrainCurrentNode->material & TERRAIN_CLASS_MASK : -1;
            if (banks[0].material == TERRAIN_GROUND || banks[0].height < CurrentActorPosition->vy ||
                banks[1].material == TERRAIN_GROUND || banks[1].height < CurrentActorPosition->vy)
                CurrentInput &= ~PAD_DOWN;
        }
#endif
        GetMoveSpeed(CurrentActorVelocity, CurrentInput & PAD_DOWN ? -30 : 0, 0, CurrentActorRotation->vy);
        break;
    case ACTOR_ACTION_WATER_JUMP_OUT - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->count == 1)
        {
            SpawnCurrentActorSplash(ACTOR_SPLASH_LARGE);
            if ((CurrentInput & PAD_ATTACK) && CurrentActor->kind != ACTOR_KIND_TATSUMARU)
                EquipCurrentActorWeapon(WEAPON_DRAW);
        }
        else if (CurrentActorRotation->vx)
            CurrentActorRotation->vx /= 2;
        if (CurrentActorMotion->loop > 0)
        {
            CommitActorRootPosition();
            CurrentAction = ACTOR_ACTION_JUMP_LONG;
            CurrentActorPosition->vy -= 80;
            CurrentActorRotation->vx = 0;
            ChangeCurrentActorAction(CurrentAction, 1);
            CurrentActorMotion->count = 5;
            GetMoveSpeed(CurrentActorVelocity, 150, 0, CurrentActorRotation->vy);
            PlayActorVoice(CurrentActor, ACTOR_SOUND_LONG_JUMP);
            PlayActorVoice(CurrentActor, ACTOR_VOICE_EXERTION_ALT);
        }
        break;
    case ACTOR_ACTION_WATER_GRAPPLE_AIM - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->count == 1)
        {
            PreviousCameraMode = CameraMode;
            CameraMode = CAMERA_ITEM_AIM;
            PlayActorVoice(CurrentActor, ACTOR_SOUND_ITEM_AIM);
        }
        else if (CurrentActorMotion->loop > 0)
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        else if (!(CurrentInput & PAD_USE_ITEM))
        {
            CurrentAction = ACTOR_ACTION_WATER_GRAPPLE_RELEASE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_ATTACK)
        {
            PlayActorSound(CurrentActorPosition, ACTOR_SOUND_ITEM_UNAVAILABLE);
            CurrentAction = ACTOR_ACTION_WATER_IDLE;
            CurrentActionSpeed = 1;
            CameraMode = PreviousCameraMode;
        }
        break;
    case ACTOR_ACTION_WATER_GRAPPLE_RELEASE - ACTOR_ACTION_WATER_BASE:
    {
        VECTOR direction;

        if (CurrentActorMotion->count == 1)
        {
            CameraMode = CAMERA_WAIT_RECOVERY;
            value = CurrentActorRotation->vy;
            direction = ItemAim;
            CurrentActorRotation->vy +=
                (i = GetDirection(direction.vx, direction.vz, CurrentActorRotation->vy)) <= 1500 ? i : 0;
            LaunchActorGrapple(CurrentActor, &direction);
            if (GetGrappleStatus() < 0)
            {
                CurrentAction = ACTOR_ACTION_WATER_IDLE;
                CurrentActionSpeed = 1;
                CurrentActorRotation->vy = value;
                CameraMode = PreviousCameraMode;
                return;
            }
            PlayActorVoice(CurrentActor, ACTOR_SOUND_PROJECTILE_RELEASE);
        }
        else
        {
            if (CurrentActorMotion->loop > 0)
            {
                CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
                UpdateActorVelocity(-1);
            }
            switch (i = GetGrappleStatus())
            {
            case GRAPPLE_PENDING:
                return;
            case GRAPPLE_PULLING:
                direction = ItemAim;
                i = SquareRoot0(direction.vx * direction.vx + direction.vz * direction.vz);
                part = &CurrentActor->model->parts[0];
                CurrentActorRotation->vy = GetDirection(direction.vx, direction.vz, 0);
                part->rotation.vx = ratan2(i, -direction.vy);
                part->rotation.vy = 0;
                part->rotation.vz = 0;
                part->coord.coord.t[0] = 0;
                part->coord.coord.t[1] = 0;
                part->coord.coord.t[2] = 0;
                UpdateModelPart(part);
                CurrentAction = ACTOR_ACTION_GRAPPLE_PULL;
                CurrentActionSpeed = 1;
                CurrentActorMotion->mask = MOTION_MASK_NO_ROOT;
                PlayActorVoice(CurrentActor, ACTOR_SOUND_GRAPPLE_PULL);
                SpawnCurrentActorSplash(ACTOR_SPLASH_LARGE);
                break;
            default:
                CurrentAction = ACTOR_ACTION_WATER_IDLE;
                CurrentActionSpeed = 1;
                CameraMode = PreviousCameraMode;
            }
        }
        break;
    }
    case ACTOR_ACTION_WATER_CLIMB_OUT - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->count == 1)
            SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
        else if (CurrentActorMotion->loop > 0)
            RecoverCurrentActor();
        if (CurrentActorMotion->count >= 40)
        {
            i = 45;
            if (CurrentWaterDepth != WATER_NONE)
                CurrentActorVelocity->vy = -15;
            else
                i = 20;
            GetMoveSpeed(CurrentActorVelocity, i, 0, CurrentActorRotation->vy);
        }
        break;
    case ACTOR_ACTION_WATER_DIVE - ACTOR_ACTION_WATER_BASE:
        for (i = 0; i < 4; i++)
        {
            value = GetTerrainHeight(CurrentActorPosition->vx + SwimProbeCorners[i][0] * 1000,
                CurrentWaterSurface - 100, CurrentActorPosition->vz + SwimProbeCorners[i][1] * 1000,
                TERRAIN_HEIGHT_UNCACHED);
            if (value < CurrentWaterSurface || value == TERRAIN_MISSING ||
                !(TerrainCurrentNode->material & TERRAIN_CLASS_MASK))
                escape.pad |= 1 << i;
        }
        /* Trial retains the vector from the initial surface probes. */
#if !TRIAL_ACTOR_CONTROLS
        escape.vx = TerrainEscapeDirections[escape.pad][0] * 100;
        escape.vz = TerrainEscapeDirections[escape.pad][1] * 100;
#endif
        if (escape.pad)
        {
            CurrentActorPosition->vx += escape.vx;
            CurrentActorPosition->vz += escape.vz;
        }
        if (CurrentWaterDepth == WATER_SWIMMING)
        {
            if (CurrentActorMotion->count == 1)
                SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
            else if (CurrentActorMotion->loop > 0)
                SpawnCurrentActorSplash(ACTOR_SPLASH_FOOTSTEP);
            else if (rand() % 5 == 0)
                SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
        }
        CurrentActorPosition->vy += 150;
        if (CurrentWaterBottom - CurrentWaterSurface <= WATER_WADING_MAX_DEPTH)
        {
            CurrentAction = ACTOR_ACTION_WATER_IDLE;
            CurrentActionSpeed = 1;
        }
        /* Completion can overwrite the shallow-water idle request above. */
        if (CurrentActorMotion->loop > 0)
        {
            if (CurrentActor->kind != ACTOR_KIND_TATSUMARU)
                EquipCurrentActorWeapon(WEAPON_SHEATHE);
            *CurrentActorPosition = *GetModelWorldPoint(&CurrentActor->model->parts[0].coord, 0);
            CurrentActor->height = (GetModelDimensions(CurrentActor->model)->vy + 200) / 2;
            CurrentActorRotation->vx = 0;
            CommitActorRootPosition();
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_WATER_ENTER - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->count == 1)
        {
            SpawnCurrentActorSplash(ACTOR_SPLASH_LARGE);
            if (CurrentActor->kind == ACTOR_KIND_TATSUMARU && (CurrentActor->flags & ACTOR_WEAPON_SWAP_ACTIVE))
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       WEAPON_SWAP_RESTORE);
        }
        else if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_WATER_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (rand() % 5 == 0)
            SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
        for (i = 0; i < 4; i++)
        {
            value = GetTerrainHeight(CurrentActorPosition->vx + SwimProbeCorners[i][0] * 1000,
                CurrentWaterSurface - 100, CurrentActorPosition->vz + SwimProbeCorners[i][1] * 1000,
                TERRAIN_HEIGHT_UNCACHED);
            if (value < CurrentWaterSurface || value == TERRAIN_MISSING ||
                !(TerrainCurrentNode->material & TERRAIN_CLASS_MASK))
                escape.pad |= 1 << i;
        }
        /* Trial retains the vector from the initial surface probes. */
#if !TRIAL_ACTOR_CONTROLS
        escape.vx = TerrainEscapeDirections[escape.pad][0] * 100;
        escape.vz = TerrainEscapeDirections[escape.pad][1] * 100;
#endif
        if (escape.pad)
        {
            CurrentActorPosition->vx += escape.vx;
            CurrentActorPosition->vz += escape.vz;
        }
        break;
    case ACTOR_ACTION_UNDERWATER_IDLE - ACTOR_ACTION_WATER_BASE:
        if ((CurrentInput & PAD_JUMP) && (~CurrentActor->pad.previous & PAD_JUMP))
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_STROKE;
            CurrentActionSpeed = 1;
        }
        else if ((CurrentInput & PAD_USE_ITEM) && (~CurrentActor->pad.previous & PAD_USE_ITEM) &&
            CurrentActor->inventory[ITEM_BREATH_RESTORE] && CurrentActor->selected == ITEM_BREATH_RESTORE)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_USE_BREATH_RESTORE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_DIRECTIONS)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_STEER;
            CurrentActionSpeed = 1;
        }
        if (CurrentActorMotion->count == 0 && (rand() & 1))
            SpawnCurrentActorSplash(ACTOR_SPLASH_BUBBLES);
        break;
    case ACTOR_ACTION_UNDERWATER_STEER - ACTOR_ACTION_WATER_BASE:
        if ((CurrentInput & PAD_JUMP) && (~CurrentActor->pad.previous & PAD_JUMP))
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_STROKE;
            CurrentActionSpeed = 1;
        }
        else if (!(CurrentInput & PAD_DIRECTIONS))
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            CurrentActionSpeed = 1;
        }
        else
        {
            value = CurrentActor->turn / 2;
            if (CurrentInput & PAD_RIGHT)
                CurrentActorRotation->vy += value;
            if (CurrentInput & PAD_LEFT)
                CurrentActorRotation->vy -= value;
            if ((CurrentInput & PAD_UP) && CurrentActorRotation->vx < 512)
                CurrentActorRotation->vx += value;
            if ((CurrentInput & PAD_DOWN) && CurrentActorRotation->vx > -512)
                CurrentActorRotation->vx -= value;
        }
        if (CurrentActorVelocity->vx || CurrentActorVelocity->vy || CurrentActorVelocity->vz)
        {
            CurrentActorVelocity->vx /= 2;
            CurrentActorVelocity->vz /= 2;
            CurrentActorVelocity->vy /= 2;
        }
        if (CurrentActorMotion->count == 0 && (rand() & 1))
            SpawnCurrentActorSplash(ACTOR_SPLASH_BUBBLES);
        break;
    case ACTOR_ACTION_UNDERWATER_TURN - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorRotation->vx)
            CurrentActorRotation->vx /= 2;
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_MOVE);
        else if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            CurrentActionSpeed = 1;
            CurrentActorRotation->vy += 2048;
            CurrentActor->model->parts[0].rotation.vy = 0;
            SpawnCurrentActorSplash(ACTOR_SPLASH_BUBBLES);
        }
        break;
    case ACTOR_ACTION_UNDERWATER_STROKE - ACTOR_ACTION_WATER_BASE:
    case ACTOR_ACTION_UNDERWATER_FAST_STROKE - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->action == ACTOR_ACTION_UNDERWATER_STROKE)
        {
            if (CurrentActorMotion->loop > 0)
                CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
            else if (CurrentActorMotion->loop < 0)
            {
                CurrentActorMotion->loop--;
                if (CurrentActorMotion->loop <= -31)
                {
                    CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
                    CurrentActionSpeed = 1;
                }
                else
                {
                    value = 0;
                    for (i = 0; i < 7; i++)
                        if (CurrentActor->pad.history[i] & PAD_JUMP)
                            value++;
                    if (value >= 3)
                    {
                        CurrentAction = ACTOR_ACTION_UNDERWATER_FAST_STROKE;
                        CurrentActionSpeed = 1;
                    }
                    else if (value)
                        CurrentActorMotion->loop = 0;
                }
            }
        }
        else if (CurrentActorMotion->loop >= 2)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_STROKE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentActorMotion->loop)
        {
            value = 0;
            for (i = 0; i < 7; i++)
                if (CurrentActor->pad.history[i] & PAD_JUMP)
                    value++;
            if (value >= 3)
                CurrentActorMotion->loop = 0;
        }
        if (CurrentActorMotion->count == 1 && (rand() & 1))
            SpawnCurrentActorSplash(ACTOR_SPLASH_BUBBLES);
        if ((CurrentInput & (PAD_JUMP | PAD_CROUCH)) == (PAD_JUMP | PAD_CROUCH))
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_TURN;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & (PAD_JUMP | PAD_DIRECTIONS))
        {
            value = CurrentActor->turn;
            if (CurrentInput & PAD_RIGHT)
                CurrentActorRotation->vy += value;
            if (CurrentInput & PAD_LEFT)
                CurrentActorRotation->vy -= value;
            if ((CurrentInput & PAD_UP) && CurrentActorRotation->vx < 512)
                CurrentActorRotation->vx += value;
            if ((CurrentInput & PAD_DOWN) && CurrentActorRotation->vx > -512)
                CurrentActorRotation->vx -= value;
            UpdateActorVelocity(1);
            GetMoveSpeed(&offset, CurrentActorMotion->motion->forward_speed, CurrentActorMotion->motion->side_speed,
                CurrentActorRotation->vx);
            CurrentActorVelocity->vy = -offset.vx;
        }
        break;
    case ACTOR_ACTION_UNDERWATER_PICKUP - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_WATER_HIDE - ACTOR_ACTION_WATER_BASE:
        if (!(CurrentInput & PAD_CROUCH))
        {
            CurrentAction = ACTOR_ACTION_WATER_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & (PAD_LEFT | PAD_RIGHT))
            TurnSwimmer((short)(CurrentActor->turn / 3));
        if (CurrentActorMotion->count == 1)
            ShowHeldActorItem(ITEM_PIPE_MODEL);
        if (CurrentAction != ACTOR_ACTION_WATER_HIDE)
            HideHeldActorItem();
        if (rand() % 10 == 0)
            SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
        break;
    case ACTOR_ACTION_UNDERWATER_USE_BREATH_RESTORE - ACTOR_ACTION_WATER_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentActorMotion->count == 1)
            CurrentActor->inventory[ITEM_BREATH_RESTORE]--;
        else if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2)
        {
            RestoreActorBreath(CurrentActor);
            SpawnActorHealing(CurrentActor, HEALING_EFFECT_BREATH);
        }
        break;
    }
    if (CurrentWaterDepth != WATER_SUBMERGED &&
        ((CurrentActorMotion->loop >= 0 && CurrentActorMotion->count == 0) || GameTick % 30 == 0))
        SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
}
