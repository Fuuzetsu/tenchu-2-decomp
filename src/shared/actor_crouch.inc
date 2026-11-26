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

    switch ((short)(CurrentActorMotion->action - 0x200))
    {
    case 0:
#if !TRIAL_ACTOR_CONTROLS
        if (CurrentActorMotion->count == 1 - CurrentActorMotion->motion->blend &&
            (body = FindActor(CurrentActor, 1000)) && !body->health &&
            body->motion.loop == -32768 && !body->inventory[20])
        {
            VECTOR *delta = GetVectorDifference(CurrentActorPosition, body->position);

            if (abs(GetDirection(delta->vx, delta->vz, CurrentActorRotation->vy)) < 513)
            {
                result = 0;
                for (value = 0; value < 20; value++)
                {
                    if (!body->inventory[value])
                        continue;
                    if (value == 15 || SaveState->stock[CurrentCharacter][value] != 255)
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
                body->inventory[20] = 255;
                if (result)
                {
                    PlayActorSound(CurrentActorPosition, 7);
                    CurrentAction = 0x801;
                    CurrentActionSpeed = 1;
                }
                else
                    PlayActorSound(CurrentActorPosition, 6);
                return;
            }
        }
        else
#endif
        {
            PadCommands = ActorCrouchingCommands;
            result = GetCommand(&CurrentActor->pad);
            if (result != -1)
            {
                CurrentAction = result;
                CurrentActionSpeed = 1;
                return;
            }
            if (CurrentInput & 0x20)
            {
                CurrentAction = 0x203;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & 0x80)
            {
                CurrentAction = 0x204;
                CurrentActionSpeed = 1;
            }
            else if ((CurrentInput & 0x4000) && (~CurrentActor->pad.previous & 0x4000))
            {
                CurrentAction = 0x220;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case 1:
        if (!(CurrentInput & 0x10))
        {
            CurrentAction = 0x200;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & 0xa0)
        {
            SVECTOR *rotation = CurrentActorRotation;
            int turn = CurrentActor->turn / 2;
            int yaw = rotation->vy;

            rotation->vy = yaw + turn * (CurrentInput & 0x20 ? 1 : -1);
            UpdateActorVelocity(1);
        }
        break;
    case 2:
        if (!(CurrentInput & 0x40))
        {
            CurrentAction = 0x200;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & 0xa0)
        {
            SVECTOR *rotation = CurrentActorRotation;
            int turn = CurrentActor->turn / 2;
            int yaw = rotation->vy;

            rotation->vy = yaw + turn * (CurrentInput & 0x20 ? 1 : -1);
            UpdateActorVelocity(1);
        }
        break;
    case 3:
        if (!(CurrentInput & 0x20))
        {
            CurrentAction = 0x200;
            CurrentActionSpeed = 1;
        }
        break;
    case 4:
        if (!(CurrentInput & 0x80))
        {
            CurrentAction = 0x200;
            CurrentActionSpeed = 1;
        }
        break;
    case 0x20:
        if (CurrentActorMotion->loop > 0)
        {
            CommitActorRootPosition();
            CurrentActorRotation->vy += 2048;
            CurrentActor->model->parts[0].rotation.vy =
                CurrentActorMotion->motion->rotation[0][0].y;
        }
    case 0x10:
    case 0x11:
    case 0x12:
    case 0x13:
#if !TRIAL_ACTOR_CONTROLS
        if ((CurrentActor->flags & ACTOR_TERRAIN_STEPS) &&
            (CurrentActorVelocity->vx || CurrentActorVelocity->vz) &&
            CurrentActor->terrain.height < (short)CurrentActor->height &&
            GetTerrainHeight(CurrentActorPosition->vx,
                CurrentActorPosition->vy - (short)CurrentActor->height,
                CurrentActorPosition->vz, TERRAIN_HEIGHT_BASE) != TERRAIN_MISSING)
        {
            switch (TerrainCurrentNode->material & 0xc000)
            {
            case 0x8000:
                if (abs(TerrainCurrentNode->dy /
                    (TerrainCurrentNode->x2 - TerrainCurrentNode->x1)) > 1)
                    UpdateActorVelocity(-1);
                break;
            case 0xc000:
                if (abs(TerrainCurrentNode->dy /
                    (TerrainCurrentNode->z2 - TerrainCurrentNode->z1)) > 1)
                    UpdateActorVelocity(-1);
                break;
            }
        }
#endif
        if (CurrentActorMotion->loop > 0)
        {
            if ((CurrentActor->flags & ACTOR_WEAPON_DRAWN) && ((short)CurrentInput & 0x8000))
                StartCurrentActorAttack();
            else
            {
                CurrentAction = 0x200;
                CurrentActionSpeed = 1;
            }
        }
        break;
    }
    if (CurrentActorMotion->count == 1 && CurrentActorMotion->action != 0x200)
    {
        if (CurrentWaterDepth != -1 &&
            CurrentActor->terrain.height <= (short)CurrentActor->height)
            SpawnCurrentActorSplash(2);
        else
            PlayActorVoice(CurrentActor, 0x13);
    }
    if (CurrentActorMotion->action > 0x20f)
        return;
    GetMoveSpeed(&move, CurrentActorMotion->motion->forward_speed,
        CurrentActorMotion->motion->side_speed, CurrentActorRotation->vy);
    value = GetTerrainHeight(CurrentActorPosition->vx + move.vx * 16,
        CurrentActorPosition->vy - 100, CurrentActorPosition->vz + move.vz * 16,
        TERRAIN_HEIGHT_SURFACE);
    if (!(CurrentActor->terrain.material & 0xf00) &&
        ((unsigned short)TerrainCurrentNode->material & 0xf00))
        value = CurrentActorPosition->vy + (short)CurrentActor->width + 1;
    if (CurrentActorPosition->vy + (short)CurrentActor->width < value &&
        !(CurrentInput & 0x2000))
    {
        UpdateActorVelocity(-1);
        CurrentInput &= ~0x50;
    }
    if (!(CurrentInput & 0x800))
        RecoverCurrentActor();
    else if ((CurrentInput & 0x8000) && (~CurrentActor->pad.previous & 0x8000))
        StartCurrentActorAttack();
    else if (CurrentInput & 0x2000)
    {
        if (~CurrentActor->pad.previous & 0x2000)
            StartCurrentActorCarry();
        else if (CurrentInput & 0xf0)
        {
            if (CurrentInput & 0x10)
            {
                CurrentAction = 0x210;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & 0x40)
            {
                CurrentAction = 0x211;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & 0x20)
            {
                CurrentAction = 0x212;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & 0x80)
            {
                CurrentAction = 0x213;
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
        if (CurrentInput & 0x1000)
            StartCurrentActorItem();
        else if (CurrentInput & 0x10)
        {
            CurrentAction = 0x201;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & 0x40)
        {
            CurrentAction = 0x202;
            CurrentActionSpeed = 1;
        }
    }
    if (!CurrentActorMotion->count && CurrentWaterDepth != -1)
        SpawnCurrentActorSplash(3);
}
