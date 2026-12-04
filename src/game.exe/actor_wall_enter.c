#include "actor_ai.h"

TerrainProbe *TryEnterCurrentActorWall(void)
{
    enum { WALL_PROBE_MARGIN = 100, WALL_DIAGONAL_ANGLE_BIT = 0x200 };
    SVECTOR move;
    short angle;

    if (CurrentActor->kind >= 3)
        return 0;
    if (ActorPreviousRadarValue == ACTOR_RADAR_COMBAT)
        return 0;
    if (CurrentActor->terrain.material & TERRAIN_CLASS_MASK)
        return 0;
    ProbeTerrain(CurrentActorPosition->vx,
        CurrentActorPosition->vy - (short)CurrentActor->height,
        CurrentActorPosition->vz, CurrentActor->width + WALL_PROBE_MARGIN, &ActorWallProbe);
    if ((CurrentActor->terrain.material | ActorWallProbe.material) & TERRAIN_SLOPED)
        return 0;
    if ((angle = TerrainWallAngles[ActorWallProbe.blocked]) == -1)
        return 0;
    if (CurrentActor->state != ACTOR_STATE_WALL && (angle & WALL_DIAGONAL_ANGLE_BIT))
        return 0;
    GetMoveSpeed(&move, CurrentActor->width + WALL_PROBE_MARGIN, 0, angle);
    if (GetTerrainHeight(CurrentActorPosition->vx - move.vx,
        CurrentActorPosition->vy - (short)CurrentActor->height,
        CurrentActorPosition->vz - move.vz, TERRAIN_HEIGHT_BASE) != TERRAIN_MISSING)
        return 0;
    if (CurrentActor->state != ACTOR_STATE_WALL && (CurrentInput & PAD_CROUCH))
    {
        CurrentAction = ACTOR_ACTION_WALL_IDLE;
        CurrentActionSpeed = 1;
    }
    return &ActorWallProbe;
}
