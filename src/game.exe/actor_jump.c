#include "actor_control.h"

int abs(int value);

void ControlCurrentActorJump(void)
{
    SVECTOR move;
    TerrainProbe *wall;
    short forward, side, adjustment;

    if (CurrentActorMotion->loop > 0 ||
        (CurrentActorMotion->count >= 2 && (CurrentActor->flags & ACTOR_FLOOR_CONTACT)))
    {
        if (CurrentAction == ACTOR_ACTION_JUMP_TURN &&
            (CurrentActorMotion->count > CurrentActorMotion->motion->time / 2 ||
                CurrentActorMotion->loop > 0))
        {
            CurrentActorRotation->vy += 2048;
            CurrentActor->model->parts[0].rotation.vy += 2048;
        }
        if (CurrentActor->terrain.height > (short)CurrentActor->height)
            CurrentAction = ACTOR_ACTION_FALL;
        else
            CurrentAction = ACTOR_ACTION_LAND;
        CurrentActionSpeed = 0;
        return;
    }
    if (CurrentActor->flags & ACTOR_BLOCKER_CONTACT)
    {
        CurrentAction = ACTOR_ACTION_FALL;
        CurrentActionSpeed = 0;
        return;
    }
    if (CurrentActorMotion->count >= 0)
    {
        if (CurrentAction == ACTOR_ACTION_JUMP_LONG)
            adjustment = 10;
        else if (CurrentAction == ACTOR_ACTION_JUMP_TURN)
            adjustment = 20;
        else
            adjustment = 15;
        CurrentActorVelocity->vy =
            (CurrentActorMotion->count - (CurrentActorMotion->motion->time >> 1)) * adjustment;
    }
    else
    {
        CurrentActorPosition->vx -= CurrentActorVelocity->vx;
        CurrentActorPosition->vz -= CurrentActorVelocity->vz;
    }
    if ((CurrentInput & PAD_JUMP) && (~CurrentActor->pad.previous & PAD_JUMP) &&
        CurrentActorVelocity->vy > 0 &&
        CurrentAction != ACTOR_ACTION_JUMP_WALL_REBOUND && CurrentAction != ACTOR_ACTION_JUMP_TURN)
    {
        TerrainOptions = TERRAIN_PROBE_WALL_REBOUND;
        wall = ProbeTerrain(CurrentActorPosition->vx,
            CurrentActorPosition->vy - (short)CurrentActor->height / 2,
            CurrentActorPosition->vz, (short)(CurrentActor->width + 300), 0);
        TerrainOptions = 0;
        if (wall->blocked && ChangeCurrentActorAction(ACTOR_ACTION_JUMP_WALL_REBOUND, 0) != -1)
        {
            CurrentAction = ACTOR_ACTION_JUMP_WALL_REBOUND;
            CurrentActionSpeed = 0;
            PlayActorVoice(CurrentActor, ACTOR_VOICE_EXERTION);
            RumbleActor(CurrentActor, 2, 1);
            adjustment = TerrainWallAngles[wall->blocked];
            if (adjustment == -1)
            {
                CurrentActorVelocity->vx = -CurrentActorVelocity->vx;
                CurrentActorVelocity->vz = -CurrentActorVelocity->vz;
            }
            else
                GetMoveSpeed(CurrentActorVelocity, -120, 0,
                    CurrentActorRotation->vy = adjustment + 2048);
        }
    }
    else if (((short)CurrentInput & PAD_ATTACK) && CurrentActorVelocity->vy > 0 &&
        CurrentAction != ACTOR_ACTION_JUMP_TURN)
        StartCurrentActorAttack();
    else if (CurrentInput & PAD_DIRECTIONS)
    {
        side = 0;
        forward = 0;
        if (CurrentInput & PAD_UP)
            forward = 10;
        if (CurrentInput & PAD_DOWN)
            forward = -10;
        if (CurrentInput & PAD_LEFT)
            side = 10;
        if (CurrentInput & PAD_RIGHT)
            side = -10;
        GetMoveSpeed(&move, forward, side, CurrentActorRotation->vy);
        move.vx += CurrentActorVelocity->vx;
        move.vz += CurrentActorVelocity->vz;
        if (abs(move.vx) <= 100 && abs(move.vz) <= 100)
        {
            CurrentActorVelocity->vx = move.vx;
            CurrentActorVelocity->vz = move.vz;
        }
    }
    if ((CurrentActor->flags & ACTOR_TERRAIN_STEPS) &&
        (CurrentActorVelocity->vx || CurrentActorVelocity->vz) &&
        CurrentActor->terrain.height < (short)CurrentActor->height &&
        GetTerrainHeight(CurrentActorPosition->vx,
            CurrentActorPosition->vy - (short)CurrentActor->height,
            CurrentActorPosition->vz, TERRAIN_HEIGHT_BASE) != TERRAIN_MISSING)
    {
        if (abs(TerrainCurrentNode->dy / (TerrainCurrentNode->x2 - TerrainCurrentNode->x1)) >= 2 ||
            abs(TerrainCurrentNode->dy / (TerrainCurrentNode->z2 - TerrainCurrentNode->z1)) >= 2)
            UpdateActorVelocity(-1);
    }
}
