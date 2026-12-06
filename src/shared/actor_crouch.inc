#include "actor_ai.h"
#include "item.h"
#include "save_state.h"

int abs(int value);

void ControlCurrentActorCrouch(void)
{
    SVECTOR move;
#if !TRIAL_ACTOR_CONTROLS
    Actor *body;
#endif
    int value, result;

    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_CROUCH_BASE))
    {
    case ACTOR_ACTION_CROUCH_IDLE - ACTOR_ACTION_CROUCH_BASE:
#if !TRIAL_ACTOR_CONTROLS
        if (CurrentActorMotion->count == 1 - CurrentActorMotion->motion->blend &&
            (body = FindActor(CurrentActor, 1000)) && !body->health &&
            body->motion.loop == MOTION_LOOP_CORPSE && !body->inventory[ITEM_RESURRECTION])
        {
            VECTOR *delta = GetVectorDifference(CurrentActorPosition, body->position);

            if (abs(GetDirection(delta->vx, delta->vz, CurrentActorRotation->vy)) < 513)
            {
                result = 0;
                for (value = 0; value < 20; value++)
                {
                    if (!body->inventory[value])
                        continue;
                    if (value == ITEM_HEALING_RICE || SaveState->stock[CurrentCharacter][value] != 255)
                    {
                        body->inventory[value] /= 2;
                        if (body->inventory[value])
                        {
                            NotifyItemPickup(value);
                            result++;
                        }
                        CurrentActor->inventory[value] += body->inventory[value];
                        body->inventory[value] = 0;
                    }
                }
                /* Corpses reuse the resurrection slot as a searched marker. */
                body->inventory[ITEM_RESURRECTION] = 255;
                if (result)
                {
                    PlayActorSound(CurrentActorPosition, 7);
                    CurrentAction = ACTOR_ACTION_SEARCH_BODY;
                    CurrentActionSpeed = 1;
                }
                else
                    PlayActorSound(CurrentActorPosition, ACTOR_SOUND_ITEM_UNAVAILABLE);
                return;
            }
        }
        else
#endif
        {
            PadCommands = ActorCrouchingCommands;
            result = GetCommand(&CurrentActor->pad);
            if (result != PAD_COMMAND_NONE)
            {
                CurrentAction = result;
                CurrentActionSpeed = 1;
                return;
            }
            if (CurrentInput & PAD_RIGHT)
            {
                CurrentAction = ACTOR_ACTION_CROUCH_RIGHT;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = ACTOR_ACTION_CROUCH_LEFT;
                CurrentActionSpeed = 1;
            }
            else if ((CurrentInput & PAD_JUMP) && (~CurrentActor->pad.previous & PAD_JUMP))
            {
                CurrentAction = ACTOR_ACTION_CROUCH_TURN;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case ACTOR_ACTION_CROUCH_FORWARD - ACTOR_ACTION_CROUCH_BASE:
        if (!(CurrentInput & PAD_UP))
        {
            CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_HORIZONTAL)
        {
            SVECTOR *rotation = CurrentActorRotation;
            int turn = CurrentActor->turn / 2;
            int yaw = rotation->vy;

            rotation->vy = yaw + turn * (CurrentInput & PAD_RIGHT ? 1 : -1);
            UpdateActorVelocity(1);
        }
        break;
    case ACTOR_ACTION_CROUCH_BACKWARD - ACTOR_ACTION_CROUCH_BASE:
        if (!(CurrentInput & PAD_DOWN))
        {
            CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_HORIZONTAL)
        {
            SVECTOR *rotation = CurrentActorRotation;
            int turn = CurrentActor->turn / 2;
            int yaw = rotation->vy;

            rotation->vy = yaw + turn * (CurrentInput & PAD_RIGHT ? 1 : -1);
            UpdateActorVelocity(1);
        }
        break;
    case ACTOR_ACTION_CROUCH_RIGHT - ACTOR_ACTION_CROUCH_BASE:
        if (!(CurrentInput & PAD_RIGHT))
        {
            CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_CROUCH_LEFT - ACTOR_ACTION_CROUCH_BASE:
        if (!(CurrentInput & PAD_LEFT))
        {
            CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_CROUCH_TURN - ACTOR_ACTION_CROUCH_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            CommitActorRootPosition();
            CurrentActorRotation->vy += 2048;
            CurrentActor->model->parts[0].rotation.vy =
                CurrentActorMotion->motion->rotation[0][0].y;
        }
    case ACTOR_ACTION_CROUCH_DODGE_FORWARD - ACTOR_ACTION_CROUCH_BASE:
    case ACTOR_ACTION_CROUCH_DODGE_BACKWARD - ACTOR_ACTION_CROUCH_BASE:
    case ACTOR_ACTION_CROUCH_DODGE_RIGHT - ACTOR_ACTION_CROUCH_BASE:
    case ACTOR_ACTION_CROUCH_DODGE_LEFT - ACTOR_ACTION_CROUCH_BASE:
#if !TRIAL_ACTOR_CONTROLS
        if ((CurrentActor->flags & ACTOR_TERRAIN_STEPS) &&
            (CurrentActorVelocity->vx || CurrentActorVelocity->vz) &&
            CurrentActor->terrain.height < (short)CurrentActor->height &&
            GetTerrainHeight(CurrentActorPosition->vx,
                CurrentActorPosition->vy - (short)CurrentActor->height,
                CurrentActorPosition->vz, TERRAIN_HEIGHT_BASE) != TERRAIN_MISSING)
        {
            switch (TerrainCurrentNode->material & TERRAIN_SHAPE_MASK)
            {
            case TERRAIN_SLOPE_X:
                if (abs(TerrainCurrentNode->dy /
                    (TerrainCurrentNode->x2 - TerrainCurrentNode->x1)) > 1)
                    UpdateActorVelocity(-1);
                break;
            case TERRAIN_SLOPE_Z:
                if (abs(TerrainCurrentNode->dy /
                    (TerrainCurrentNode->z2 - TerrainCurrentNode->z1)) > 1)
                    UpdateActorVelocity(-1);
                break;
            }
        }
#endif
        if (CurrentActorMotion->loop > 0)
        {
            if ((CurrentActor->flags & ACTOR_WEAPON_DRAWN) && ((short)CurrentInput & PAD_ATTACK))
                StartCurrentActorAttack();
            else
            {
                CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
                CurrentActionSpeed = 1;
            }
        }
        break;
    }
    if (CurrentActorMotion->count == 1 &&
        CurrentActorMotion->action != ACTOR_ACTION_CROUCH_IDLE)
    {
        if (CurrentWaterDepth != WATER_NONE &&
            CurrentActor->terrain.height <= (short)CurrentActor->height)
            SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
        else
            PlayActorVoice(CurrentActor, ACTOR_SOUND_MOVEMENT_START);
    }
    if (CurrentActorMotion->action >= ACTOR_ACTION_CROUCH_DODGE_FORWARD)
        return;
    GetMoveSpeed(&move, CurrentActorMotion->motion->forward_speed,
        CurrentActorMotion->motion->side_speed, CurrentActorRotation->vy);
    value = GetTerrainHeight(CurrentActorPosition->vx + move.vx * 16,
        CurrentActorPosition->vy - 100, CurrentActorPosition->vz + move.vz * 16,
        TERRAIN_HEIGHT_SURFACE);
    if (!(CurrentActor->terrain.material & TERRAIN_CLASS_MASK) &&
        ((unsigned short)TerrainCurrentNode->material & TERRAIN_CLASS_MASK))
        value = CurrentActorPosition->vy + (short)CurrentActor->width + 1;
    if (CurrentActorPosition->vy + (short)CurrentActor->width < value &&
        !(CurrentInput & PAD_SPECIAL))
    {
        UpdateActorVelocity(-1);
        CurrentInput &= ~(PAD_UP | PAD_DOWN);
    }
    if (!(CurrentInput & PAD_CROUCH))
        RecoverCurrentActor();
    else if ((CurrentInput & PAD_ATTACK) && (~CurrentActor->pad.previous & PAD_ATTACK))
        StartCurrentActorAttack();
    else if (CurrentInput & PAD_SPECIAL)
    {
        if (~CurrentActor->pad.previous & PAD_SPECIAL)
            StartCurrentActorCarry();
        else if (CurrentInput & PAD_DIRECTIONS)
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
        }
        else
            goto wall;
    }
    else
    {
    wall:
        if (TryEnterCurrentActorWall())
            return;
        if (CurrentInput & PAD_USE_ITEM)
            StartCurrentActorItem();
        else if (CurrentInput & PAD_UP)
        {
            CurrentAction = ACTOR_ACTION_CROUCH_FORWARD;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_DOWN)
        {
            CurrentAction = ACTOR_ACTION_CROUCH_BACKWARD;
            CurrentActionSpeed = 1;
        }
    }
    if (!CurrentActorMotion->count && CurrentWaterDepth != WATER_NONE)
        SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
}
