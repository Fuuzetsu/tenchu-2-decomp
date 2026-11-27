#include "actor_ai.h"
#include "item.h"

int abs(int value);

void ControlCurrentActorWall(void)
{
    SVECTOR move;
    VECTOR direction;
    ModelInstance *model;
    TerrainProbe *wall;
    short action, angle, next, yaw, direction_index;
    int rounded_yaw, delta;
    MotionKey *rotation;

    model = CurrentActor->model;
    switch ((short)(CurrentActorMotion->action - 0x300))
    {
    case 0:
        if (CurrentActorMotion->count < 0)
        {
            wall = TryEnterCurrentActorWall();
            if (!wall)
            {
                CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
                CurrentActionSpeed = 1;
                CurrentActorMotion->mask = -1;
                return;
            }
            rounded_yaw = CurrentActorRotation->vy & 0xc00;
            if (CurrentActorRotation->vy & 0x200)
                rounded_yaw += 0x400;
            next = rounded_yaw;
            if (wall->blocked == 12 && rounded_yaw == 4096)
                angle = 0;
            else
                angle = TerrainWallAngles[wall->blocked] - next;
            delta = angle;
            if (!delta)
                CurrentActorRotation->vy += 2048;
            if (abs(delta) > 2048)
            {
                delta = delta > 0 ? delta - 4096 : delta + 4096;
                angle = delta;
            }
            if ((angle & 0xf00) == 0x800)
                angle = 2048;
            CurrentActorRotation->vy +=
                (next - CurrentActorRotation->vy) / -CurrentActorMotion->count;
            /* Alignment edits the shared clip keys in place. */
            CurrentActorMotion->motion->rotation[0]->y = angle;
            rotation = CurrentActorMotion->motion->rotation[2];
            if (angle & 0x400)
                rotation->y = -angle;
            else
                rotation->y = 0;
            GetMoveSpeed(&move, -300, 0, angle);
            CurrentActorMotion->motion->position->x = move.vx;
            CurrentActorMotion->motion->position->z = move.vz;
        }
        else if (CurrentActorMotion->loop > 0)
            CurrentActorMotion->loop = -1;

        PadCommands = ActorCrouchingCommands;
        action = GetCommand(&CurrentActor->pad);
        if (action != -1)
        {
            CurrentAction = action;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = -1;
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            CurrentActorMotion->count = -5;
            return;
        }
        if (CurrentActorMotion->loop == -1)
        {
            if (CurrentInput & PAD_DIRECTIONS)
            {
                if (CurrentInput & PAD_SPECIAL)
                {
                    if (CurrentInput & PAD_UP)
                    {
                        CurrentAction = ACTOR_ACTION_CROUCH_DODGE_FORWARD;
                        CurrentActionSpeed = 1;
                    }
                    else if (CurrentInput & PAD_DOWN)
                    {
                        CurrentAction = ACTOR_ACTION_CROUCH_DODGE_BACKWARD;
                        CurrentActionSpeed = 1;
                    }
                    else if (CurrentInput & PAD_RIGHT)
                    {
                        CurrentAction = ACTOR_ACTION_CROUCH_DODGE_RIGHT;
                        CurrentActionSpeed = 1;
                    }
                    else if (CurrentInput & PAD_LEFT)
                    {
                        CurrentAction = ACTOR_ACTION_CROUCH_DODGE_LEFT;
                        CurrentActionSpeed = 1;
                    }
                    CurrentActorMotion->mask = -1;
                    ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
                    CurrentActorMotion->count = -5;
                    return;
                }
                angle = (model->parts[0].rotation.vy >> 10) & 3;
                for (direction_index = 0;
                    !(((short)CurrentInput >> (direction_index + 4)) & 1); direction_index++)
                    ;
                if (angle != ((direction_index + 2) & 3))
                {
                    UpdateMotion(CurrentActorMotion,
                        CurrentAction = angle == ((direction_index + 1) & 3) ? 0x301 : 0x302);
                    CurrentActor->state = ACTOR_STATE_WALL;
                    CurrentActorVelocity->vz = 0;
                    CurrentActorVelocity->vx = 0;
                    CurrentActorMotion->mask = -2;
                    model->parts[0].rotation.vx = -105;
                    UpdateModelPart(&model->parts[0]);
                }
            }
            else if ((CurrentInput & PAD_USE_ITEM) && (~CurrentActor->pad.previous & PAD_USE_ITEM))
            {
                angle = (model->parts[0].rotation.vy >> 10) & 3;
                action = 0;
                switch (CameraMode)
                {
                default:
                    return;
                case CAMERA_WALL_LEFT:
                    if (angle == 2)
                        action = 0x310;
                    break;
                case CAMERA_PEEK_LEFT:
                    if (angle == 3)
                        action = 0x310;
                    break;
                case CAMERA_WALL_RIGHT:
                    if (angle == 2)
                        action = 0x311;
                    break;
                case CAMERA_PEEK_RIGHT:
                    if (angle == 1)
                        action = 0x311;
                    break;
                }
                if (ConsumeActorItem(CurrentActor) == 0)
                {
                    switch (CurrentActor->active_item)
                    {
                    case 5:
                    case 6:
                    case 18:
                    case 10:
                    case 11:
                        break;
                    default:
                        action = 0;
                        break;
                    }
                    if (action)
                    {
                        CurrentAction = action;
                        CurrentActionSpeed = 1;
                        CurrentActorMotion->mask = -2;
                    }
                    else
                    {
                        PlayActorSound(CurrentActorPosition, 6);
                        CurrentActor->inventory[CurrentActor->active_item]++;
                    }
                }
            }
        }
        break;
    case 1:
    case 2:
        PadCommands = ActorCrouchingCommands;
        action = GetCommand(&CurrentActor->pad);
        if (action != -1)
        {
            CurrentAction = action;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = -1;
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            CurrentActorMotion->count = -5;
            return;
        }
        if (CurrentActorMotion->count >= 0)
        {
            if (CurrentInput & PAD_DIRECTIONS)
            {
                angle = (model->parts[0].rotation.vy >> 10) & 3;
                for (direction_index = 0;
                    !(((short)CurrentInput >> (direction_index + 4)) & 1); direction_index++)
                    ;
                if (angle != ((direction_index + 2) & 3))
                {
                    next = 0x302;
                    if (angle == ((direction_index + 1) & 3))
                        next = 0x301;
                    if (CurrentAction != next)
                    {
                        UpdateMotion(CurrentActorMotion, CurrentAction = next);
                    }
                    if (CurrentInput & PAD_UP)
                        GetMoveSpeed(CurrentActorVelocity, 30, 0, CurrentActorRotation->vy);
                    else if (CurrentInput & PAD_DOWN)
                        GetMoveSpeed(CurrentActorVelocity, -30, 0, CurrentActorRotation->vy);
                    else if (CurrentInput & PAD_LEFT)
                        GetMoveSpeed(CurrentActorVelocity, 0, 30, CurrentActorRotation->vy);
                    else if (CurrentInput & PAD_RIGHT)
                        GetMoveSpeed(CurrentActorVelocity, 0, -30, CurrentActorRotation->vy);
                    yaw = model->parts[0].rotation.vy + CurrentActorRotation->vy;
                    yaw &= 0xfff;
                    CurrentActorPosition->vx += CurrentActorVelocity->vx;
                    CurrentActorPosition->vz += CurrentActorVelocity->vz;
                    wall = TryEnterCurrentActorWall();
                    if (wall && yaw != TerrainWallAngles[wall->blocked])
                    {
                        if (angle == direction_index)
                            CurrentInput = 0;
                        else
                            wall = 0;
                    }
                    if (!wall)
                    {
                        CurrentActorPosition->vx -= CurrentActorVelocity->vx;
                        CurrentActorPosition->vz -= CurrentActorVelocity->vz;
                        UpdateMotion(CurrentActorMotion, CurrentAction = 0x300);
                        CurrentActorMotion->loop = -1;
                        CurrentActorMotion->mask = -1;
                    }
                    CurrentActorVelocity->vz = 0;
                    CurrentActorVelocity->vx = 0;
                    if (CurrentActorMotion->count == 1)
                        PlayActorVoice(CurrentActor, 17);
                }
            }
            else
            {
                CurrentAction = 0x300;
                CurrentActionSpeed = 1;
                CurrentActorMotion->mask = -1;
            }
        }
        break;
    case 0x10:
    case 0x11:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = 0x300;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = -1;
            return;
        }
        if (CurrentActorMotion->count != CurrentActorMotion->motion->time * 2 / 3)
            return;
        GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
        switch (CurrentActor->active_item)
        {
        case 5:
            SpawnActorCaltrops(CurrentActor);
            break;
        case 6:
            ThrowActorGrenade(CurrentActor, &direction);
            break;
        case 18:
            ThrowActorSleepingBomb(CurrentActor, &direction);
            break;
        case 10:
            ThrowActorSmokeBomb(CurrentActor);
            break;
        case 11:
            ThrowActorPoisonedRice(CurrentActor);
            break;
        }
        return;
    }

    if (!(CurrentInput & PAD_CROUCH))
    {
        action = CurrentActorMotion->action;
        UpdateActorVelocity(-1);
        RecoverCurrentActor();
        CurrentActorMotion->mask = -1;
        CurrentActorMotion->count = -5;
        if (!(CurrentInput & PAD_UP))
            return;
        angle = CameraMode;
        if (action == 0x301 && angle == CAMERA_PEEK_RIGHT)
        {
            CurrentActor->model->parts[0].rotation.vy += 1024;
            GetMoveSpeed(CurrentActorVelocity, 50, 0, CurrentActorRotation->vy);
            action = ACTOR_ACTION_READY_DODGE_RIGHT;
            CurrentActorRotation->vy -= 1024;
        }
        else if (action == 0x302 && angle == CAMERA_PEEK_LEFT)
        {
            CurrentActor->model->parts[0].rotation.vy -= 1024;
            GetMoveSpeed(CurrentActorVelocity, 50, 0, CurrentActorRotation->vy);
            action = ACTOR_ACTION_READY_DODGE_LEFT;
            CurrentActorRotation->vy += 1024;
        }
        else if (action == 0x300)
        {
            if (angle == CAMERA_WALL_RIGHT)
            {
                GetMoveSpeed(CurrentActorVelocity, 0, -50, CurrentActorRotation->vy);
                action = ACTOR_ACTION_READY_DODGE_RIGHT;
            }
            else if (angle == CAMERA_WALL_LEFT)
            {
                GetMoveSpeed(CurrentActorVelocity, 0, 50, CurrentActorRotation->vy);
                action = ACTOR_ACTION_READY_DODGE_LEFT;
            }
        }
        if ((action >> 8) != 3)
        {
            ModelInstance *released_model;

            CurrentAction = action;
            CurrentActionSpeed = 0;
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            CurrentActorMotion->count = -10;
            released_model = CurrentActor->model;
            released_model->parts[0].coord.coord.t[2] = 0;
            released_model->parts[0].coord.coord.t[0] = 0;
        }
    }
    else if ((CurrentInput & PAD_ATTACK) && (~CurrentActor->pad.previous & PAD_ATTACK) &&
        !(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
    {
        CurrentAction = ACTOR_ACTION_DRAW_WEAPON;
        CurrentActionSpeed = 1;
        if (ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed) >= 0)
        {
            CurrentActorMotion->mask = -1;
            CurrentActorMotion->count = -10;
        }
    }
}
