#include "actor_ai.h"
#include "item.h"

int abs(int value);

enum {
    WALL_SHORT_BLEND = -5,
    WALL_EXIT_BLEND = -10,
    WALL_SLIDE_SPEED = 30,
    WALL_PEEK_EXIT_SPEED = 50,
    WALL_POSE_BACKSTEP = 300,
    WALL_SLIDE_PITCH = -105
};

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
    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_WALL_BASE))
    {
    case ACTOR_ACTION_WALL_IDLE - ACTOR_ACTION_WALL_BASE:
        if (CurrentActorMotion->count < 0)
        {
            wall = TryEnterCurrentActorWall();
            if (!wall)
            {
                CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
                CurrentActionSpeed = 1;
                CurrentActorMotion->mask = MOTION_MASK_ALL;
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
            GetMoveSpeed(&move, -WALL_POSE_BACKSTEP, 0, angle);
            CurrentActorMotion->motion->position->x = move.vx;
            CurrentActorMotion->motion->position->z = move.vz;
        }
        else if (CurrentActorMotion->loop > 0)
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;

        PadCommands = ActorCrouchingCommands;
        action = GetCommand(&CurrentActor->pad);
        if (action != PAD_COMMAND_NONE)
        {
            CurrentAction = action;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            CurrentActorMotion->count = WALL_SHORT_BLEND;
            return;
        }
        if (CurrentActorMotion->loop == MOTION_LOOP_STOPPED)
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
                    CurrentActorMotion->mask = MOTION_MASK_ALL;
                    ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
                    CurrentActorMotion->count = WALL_SHORT_BLEND;
                    return;
                }
                angle = (model->parts[0].rotation.vy >> 10) & 3;
                for (direction_index = 0;
                    !(((short)CurrentInput >> (direction_index + 4)) & 1); direction_index++)
                    ;
                if (angle != ((direction_index + 2) & 3))
                {
                    UpdateMotion(CurrentActorMotion,
                        CurrentAction = angle == ((direction_index + 1) & 3) ?
                            ACTOR_ACTION_WALL_SLIDE_LEFT : ACTOR_ACTION_WALL_SLIDE_RIGHT);
                    CurrentActor->state = ACTOR_STATE_WALL;
                    CurrentActorVelocity->vz = 0;
                    CurrentActorVelocity->vx = 0;
                    CurrentActorMotion->mask = MOTION_MASK_NO_ROOT;
                    model->parts[0].rotation.vx = WALL_SLIDE_PITCH;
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
                        action = ACTOR_ACTION_WALL_ITEM_LEFT;
                    break;
                case CAMERA_PEEK_LEFT:
                    if (angle == 3)
                        action = ACTOR_ACTION_WALL_ITEM_LEFT;
                    break;
                case CAMERA_WALL_RIGHT:
                    if (angle == 2)
                        action = ACTOR_ACTION_WALL_ITEM_RIGHT;
                    break;
                case CAMERA_PEEK_RIGHT:
                    if (angle == 1)
                        action = ACTOR_ACTION_WALL_ITEM_RIGHT;
                    break;
                }
                if (ConsumeActorItem(CurrentActor) == 0)
                {
                    switch (CurrentActor->active_item)
                    {
                    case ITEM_CALTROPS:
                    case ITEM_GRENADE:
                    case ITEM_SLEEPING_BOMB:
                    case ITEM_SMOKE_BOMB:
                    case ITEM_POISONED_RICE:
                        break;
                    default:
                        action = 0;
                        break;
                    }
                    if (action)
                    {
                        CurrentAction = action;
                        CurrentActionSpeed = 1;
                        CurrentActorMotion->mask = MOTION_MASK_NO_ROOT;
                    }
                    else
                    {
                        PlayActorSound(CurrentActorPosition, ACTOR_SOUND_ITEM_UNAVAILABLE);
                        CurrentActor->inventory[CurrentActor->active_item]++;
                    }
                }
            }
        }
        break;
    case ACTOR_ACTION_WALL_SLIDE_LEFT - ACTOR_ACTION_WALL_BASE:
    case ACTOR_ACTION_WALL_SLIDE_RIGHT - ACTOR_ACTION_WALL_BASE:
        PadCommands = ActorCrouchingCommands;
        action = GetCommand(&CurrentActor->pad);
        if (action != PAD_COMMAND_NONE)
        {
            CurrentAction = action;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            CurrentActorMotion->count = WALL_SHORT_BLEND;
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
                    next = ACTOR_ACTION_WALL_SLIDE_RIGHT;
                    if (angle == ((direction_index + 1) & 3))
                        next = ACTOR_ACTION_WALL_SLIDE_LEFT;
                    if (CurrentAction != next)
                    {
                        UpdateMotion(CurrentActorMotion, CurrentAction = next);
                    }
                    if (CurrentInput & PAD_UP)
                        GetMoveSpeed(CurrentActorVelocity, WALL_SLIDE_SPEED, 0, CurrentActorRotation->vy);
                    else if (CurrentInput & PAD_DOWN)
                        GetMoveSpeed(CurrentActorVelocity, -WALL_SLIDE_SPEED, 0, CurrentActorRotation->vy);
                    else if (CurrentInput & PAD_LEFT)
                        GetMoveSpeed(CurrentActorVelocity, 0, WALL_SLIDE_SPEED, CurrentActorRotation->vy);
                    else if (CurrentInput & PAD_RIGHT)
                        GetMoveSpeed(CurrentActorVelocity, 0, -WALL_SLIDE_SPEED, CurrentActorRotation->vy);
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
                        UpdateMotion(CurrentActorMotion, CurrentAction = ACTOR_ACTION_WALL_IDLE);
                        CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
                        CurrentActorMotion->mask = MOTION_MASK_ALL;
                    }
                    CurrentActorVelocity->vz = 0;
                    CurrentActorVelocity->vx = 0;
                    if (CurrentActorMotion->count == 1)
                        PlayActorVoice(CurrentActor, ACTOR_SOUND_FOOTSTEP);
                }
            }
            else
            {
                CurrentAction = ACTOR_ACTION_WALL_IDLE;
                CurrentActionSpeed = 1;
                CurrentActorMotion->mask = MOTION_MASK_ALL;
            }
        }
        break;
    case ACTOR_ACTION_WALL_ITEM_LEFT - ACTOR_ACTION_WALL_BASE:
    case ACTOR_ACTION_WALL_ITEM_RIGHT - ACTOR_ACTION_WALL_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_WALL_IDLE;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            return;
        }
        if (CurrentActorMotion->count != CurrentActorMotion->motion->time * 2 / 3)
            return;
        GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
        switch (CurrentActor->active_item)
        {
        case ITEM_CALTROPS:
            SpawnActorCaltrops(CurrentActor);
            break;
        case ITEM_GRENADE:
            ThrowActorGrenade(CurrentActor, &direction);
            break;
        case ITEM_SLEEPING_BOMB:
            ThrowActorSleepingBomb(CurrentActor, &direction);
            break;
        case ITEM_SMOKE_BOMB:
            ThrowActorSmokeBomb(CurrentActor);
            break;
        case ITEM_POISONED_RICE:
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
        CurrentActorMotion->mask = MOTION_MASK_ALL;
        CurrentActorMotion->count = WALL_SHORT_BLEND;
        if (!(CurrentInput & PAD_UP))
            return;
        angle = CameraMode;
        if (action == ACTOR_ACTION_WALL_SLIDE_LEFT && angle == CAMERA_PEEK_RIGHT)
        {
            CurrentActor->model->parts[0].rotation.vy += 1024;
            GetMoveSpeed(CurrentActorVelocity, WALL_PEEK_EXIT_SPEED, 0, CurrentActorRotation->vy);
            action = ACTOR_ACTION_READY_DODGE_RIGHT;
            CurrentActorRotation->vy -= 1024;
        }
        else if (action == ACTOR_ACTION_WALL_SLIDE_RIGHT && angle == CAMERA_PEEK_LEFT)
        {
            CurrentActor->model->parts[0].rotation.vy -= 1024;
            GetMoveSpeed(CurrentActorVelocity, WALL_PEEK_EXIT_SPEED, 0, CurrentActorRotation->vy);
            action = ACTOR_ACTION_READY_DODGE_LEFT;
            CurrentActorRotation->vy += 1024;
        }
        else if (action == ACTOR_ACTION_WALL_IDLE)
        {
            if (angle == CAMERA_WALL_RIGHT)
            {
                GetMoveSpeed(CurrentActorVelocity, 0, -WALL_PEEK_EXIT_SPEED, CurrentActorRotation->vy);
                action = ACTOR_ACTION_READY_DODGE_RIGHT;
            }
            else if (angle == CAMERA_WALL_LEFT)
            {
                GetMoveSpeed(CurrentActorVelocity, 0, WALL_PEEK_EXIT_SPEED, CurrentActorRotation->vy);
                action = ACTOR_ACTION_READY_DODGE_LEFT;
            }
        }
        if ((action >> 8) != ACTOR_STATE_WALL)
        {
            ModelInstance *released_model;

            CurrentAction = action;
            CurrentActionSpeed = 0;
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            CurrentActorMotion->count = WALL_EXIT_BLEND;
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
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            CurrentActorMotion->count = WALL_EXIT_BLEND;
        }
    }
}
