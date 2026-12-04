#include "actor_control.h"
#include "audio.h"
#include "map_model.h"
#include "trial_item.h"

int abs(int value);
int rand(void);

enum {
    FALL_ACCELERATION = 20,
    FALL_SPEED_THRESHOLD = 400,
#if TRIAL_ACTOR_CONTROLS
    MISSING_FLOOR_ESCAPE_STEP = 16,
    STATIONARY_WALL_ESCAPE_STEP = 64
#else
    MISSING_FLOOR_ESCAPE_STEP = 64,
    STATIONARY_WALL_ESCAPE_STEP = 256
#endif
};

static inline void TurnAwayFromContact(int dx, int dz)
{
    SVECTOR *rotation = CurrentActorRotation;
    int yaw = rotation->vy;
    int turn = CurrentActor->turn;

    rotation->vy = GetDirection(dx, dz, yaw) < 0 ? yaw + turn : yaw - turn;
}

static inline int CollisionTop(short index)
{
    ActorCollision *record = &ActorCollisions[index];
    SVECTOR *extent = &ActorCollisions[index].size;

    return record->position.vy - extent->vy + 200;
}

void UpdateCurrentActorPhysics(void)
{
    TerrainProbe *terrain = &CurrentActor->terrain;
    ModelPart *body = &CurrentActor->model->parts[0];
    VECTOR *query;
    Actor *other;
    /* Retail leaves SP+0x18..0x27 and SP+0x38..0x3f unaccessed.
     * The original declarations and purposes are unknown. */
    unsigned char unused_before_previous[16];
    VECTOR previous;
    unsigned char unused_after_previous[8];
    short result, wall_angle;
    int index;
#if TRIAL_ACTOR_CONTROLS
    short effect = 0;
#endif
    int material;
    unsigned short flags;

    if (ProbeTerrain(CurrentActorPosition->vx,
                     CurrentActorPosition->vy - (short)CurrentActor->height,
                     CurrentActorPosition->vz, (short)CurrentActor->width, 0)->blocked == 0)
        CurrentActor->previous = *CurrentActorPosition;
    CurrentActorPosition->vx += CurrentActorVelocity->vx;
    CurrentActorPosition->vz += CurrentActorVelocity->vz;
    CurrentActorPosition->vy += CurrentActorVelocity->vy;
    CurrentActorRotation->vy &= 0xfff;
    CurrentActor->last_vertical_velocity = CurrentActorVelocity->vy;
    CurrentActor->hit_collision = ACTOR_COLLISION_NONE;
    CurrentActor->flags &= ~ACTOR_PHYSICS_RESET_MASK;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        query = GetModelWorldPoint(&body->coord, 0);
    else
        query = CurrentActorPosition;
    TerrainCurrentNode = 0;
    ProbeTerrain(query->vx, CurrentActorPosition->vy - (short)CurrentActor->height,
                 query->vz, (short)CurrentActor->width, terrain);
#if TRIAL_ACTOR_CONTROLS
    if ((terrain->material & TERRAIN_CLASS_MASK) == TERRAIN_EFFECT &&
        (effect = GetTerrainEffect(terrain)) == MAP_ACTION_FATAL_FALL &&
        terrain->height < 20000 && CurrentActor->health != 0)
#else
    if (CurrentActor->health != 0 && CurrentActorMotion->action == ACTOR_ACTION_FALL &&
        terrain->height / 1000 == 25 && CurrentActorVelocity->vy >= 380)
    {
        if (CurrentActor == PlayerActor)
            CameraMode = CAMERA_WAIT_RECOVERY;
        goto death;
    }
    else if ((terrain->material & TERRAIN_CLASS_MASK) == TERRAIN_EFFECT &&
             GetTerrainEffect(terrain) == MAP_ACTION_FATAL_FALL &&
             terrain->height < 20000 && CurrentActor->health != 0)
#endif
    {
#if !TRIAL_ACTOR_CONTROLS
death:
#endif
        RecordActorDefeat(CurrentActor, 0);
        CurrentActor->health = 0;
        CurrentActor->previous.vx = query->vx;
        CurrentActor->previous.vy = terrain->floor;
        CurrentActor->previous.vz = query->vz;
        if (CurrentActor == PlayerActor
#if !TRIAL_ACTOR_CONTROLS
            && MapStreamingBusy == 0
#endif
           )
        {
            LoadXaArchive(DeathMusicPath, MissionMusicTracks);
            PlayXaTrack(CurrentActor->kind * 2 + 15);
        }
        else
            PlayActorVoice(CurrentActor, ACTOR_VOICE_DEATH);
#if TRIAL_ACTOR_CONTROLS
        DropActorTrialItems(CurrentActor);
#endif
    }
    CurrentWaterDepth = WATER_NONE;
    material = terrain->material & TERRAIN_CLASS_MASK;
    if (material == TERRAIN_WATER || material == TERRAIN_SUBMERGED)
    {
        CurrentWaterSurface = terrain->floor;
        if (material == TERRAIN_SUBMERGED)
        {
            CurrentWaterBottom = CurrentWaterSurface;
            CurrentWaterDepth = WATER_SUBMERGED;
            CurrentActor->flags |= ACTOR_IN_WATER;
        }
        else if (terrain->height <= (short)CurrentActor->height)
        {
            CurrentWaterBottom = GetTerrainHeight(query->vx, CurrentWaterSurface + 10, query->vz, TERRAIN_HEIGHT_UNCACHED);
            if (CurrentWaterBottom == TERRAIN_MISSING)
                CurrentWaterBottom = CurrentWaterSurface;
            /* Classification uses the narrowed signed-halfword depth. */
            result = CurrentWaterBottom - CurrentWaterSurface;
            if (result < WATER_SHALLOW_MAX_DEPTH + 1)
                CurrentWaterDepth = WATER_SHALLOW;
            else if (result <= WATER_WADING_MAX_DEPTH)
                CurrentWaterDepth = WATER_WADING;
            else
                CurrentWaterDepth = WATER_SWIMMING;
            if (terrain->height <= (short)CurrentActor->height)
            {
                if (CurrentWaterDepth < WATER_SWIMMING)
                {
                    terrain->floor = CurrentWaterBottom;
                    terrain->height = CurrentWaterBottom -
                                      (CurrentActorPosition->vy - (short)CurrentActor->height);
                }
                CurrentActor->flags |= ACTOR_IN_WATER;
            }
        }
    }
    if (material == TERRAIN_BLOCKER)
    {
        CurrentActor->flags |= ACTOR_BLOCKER_CONTACT;
        /* Original uses unscaled node Y here, unlike GetTerrainHeight. */
        CurrentActorPosition->vy = TerrainLastNode->y + (short)CurrentActor->height / 2;
        if (CurrentActorVelocity->vy < 0)
            CurrentActorVelocity->vy = 20;
    }
    else if (material == TERRAIN_SUBMERGED)
    {
        if (terrain->floor - CurrentActorPosition->vy <= (short)CurrentActor->height)
        {
            CurrentActorPosition->vy = terrain->floor - (short)CurrentActor->height;
            CurrentActorVelocity->vy = 0;
        }
    }
    else if (!(CurrentActor->flags & ACTOR_SKIP_FREE_FALL) && terrain->height > (short)CurrentActor->height)
    {
        if (!(CurrentActor->flags & ACTOR_IN_WATER))
            CurrentActor->flags |= ACTOR_AIRBORNE;
        /* The test precedes the increment; this does not clamp to 400. */
        if (CurrentActorVelocity->vy < FALL_SPEED_THRESHOLD)
            CurrentActorVelocity->vy += FALL_ACCELERATION;
    }
    else if (CurrentActorVelocity->vy > 0 ||
             (CurrentActorVelocity->vy == 0 && terrain->height < (short)CurrentActor->height))
    {
        if (CurrentActorVelocity->vy > 0)
            CurrentActor->flags |= ACTOR_FLOOR_CONTACT;
        if (terrain->floor != TERRAIN_MISSING)
            CurrentActorPosition->vy = terrain->floor;
        CurrentActorVelocity->vy = 0;
    }
    if (terrain->steps.all != 0)
    {
        CurrentActor->flags |= ACTOR_TERRAIN_STEPS;
        if (terrain->height < (short)CurrentActor->height)
            CurrentActorPosition->vy = terrain->floor;
    }
    if (terrain->blocked != 0)
    {
        CurrentActor->flags |= ACTOR_TERRAIN_BLOCKED;
        if (terrain->floor == TERRAIN_MISSING)
        {
            *CurrentActorPosition = CurrentActor->previous;
            result = ProbeTerrain(CurrentActorPosition->vx,
                                  CurrentActorPosition->vy - (short)CurrentActor->height,
                                  CurrentActorPosition->vz, 200, 0)->blocked;
            if (result != 0)
            {
                CurrentActorPosition->vx += TerrainEscapeDirections[result][0] * MISSING_FLOOR_ESCAPE_STEP;
                CurrentActorPosition->vz += TerrainEscapeDirections[result][1] * MISSING_FLOOR_ESCAPE_STEP;
            }
        }
        else
#if TRIAL_ACTOR_CONTROLS
        if (effect != MAP_ACTION_FATAL_FALL)
#endif
        {
            previous = CurrentActor->previous;
            previous.vy = CurrentActorPosition->vy - (short)CurrentActor->height;
            result = ProbeTerrain(CurrentActorPosition->vx, previous.vy, previous.vz,
                                  (short)CurrentActor->width, 0)->blocked;
            if (result != 0)
            {
                if (CurrentActorVelocity->vx * TerrainEscapeDirections[result][0] < 0)
                    CurrentActorPosition->vx = previous.vx;
                if (CurrentActorVelocity->vx == 0 && CurrentActorVelocity->vz == 0)
                    CurrentActorPosition->vx += TerrainEscapeDirections[result][0] * STATIONARY_WALL_ESCAPE_STEP;
            }
            result = ProbeTerrain(previous.vx, previous.vy, CurrentActorPosition->vz,
                                  (short)CurrentActor->width, 0)->blocked;
            if (result != 0)
            {
                if (CurrentActorVelocity->vz * TerrainEscapeDirections[result][1] < 0)
                    CurrentActorPosition->vz = previous.vz;
                if (CurrentActorVelocity->vx == 0 && CurrentActorVelocity->vz == 0)
                    CurrentActorPosition->vz += TerrainEscapeDirections[result][1] * STATIONARY_WALL_ESCAPE_STEP;
            }
            wall_angle = TerrainWallAngles[terrain->blocked];
            if (wall_angle != -1 &&
                (CurrentActor->state < ACTOR_STATE_CROUCH ||
                 CurrentActor->state == ACTOR_STATE_JUMP ||
                 CurrentActor->state == ACTOR_STATE_CROUCH))
            {
                result = CurrentActorRotation->vy - wall_angle;
                if (abs(result) > 2047)
                    result += result > 0 ? -4096 : 4096;
                if (abs(result) < 1800 || CurrentActor != PlayerActor || terrain->height != 0)
                {
                    SVECTOR *wall_rotation = CurrentActorRotation;
                    int wall_turn, wall_yaw;

                    wall_turn = CurrentActor->turn;
                    if (CurrentActor->state == ACTOR_STATE_JUMP ||
                        CurrentActor->state == ACTOR_STATE_CROUCH)
                        wall_turn /= 4;
                    wall_yaw = CurrentActorRotation->vy;
                    if (result > 0)
                        wall_rotation->vy = wall_yaw - wall_turn;
                    else
                        wall_rotation->vy = wall_yaw + wall_turn;
                    UpdateActorVelocity(1);
                    if (CurrentActor->state == ACTOR_STATE_JUMP ||
                        CurrentActor->state == ACTOR_STATE_CROUCH)
                    {
                        CurrentActorVelocity->vx >>= 1;
                        CurrentActorVelocity->vz >>= 1;
                    }
                }
            }
            if (query == CurrentActorPosition)
                query = GetModelWorldPoint(&body->coord, 0);
            if (ProbeTerrain(query->vx, query->vy - (short)CurrentActor->height,
                             query->vz, (short)CurrentActor->width, 0)->blocked != 0 ||
                CurrentActor->state == ACTOR_STATE_ATTACK)
                CurrentActor->motion.mask &= ~MOTION_MASK_ROOT_XZ;
        }
        if (!(CurrentActor->flags & ACTOR_BLOCKER_CONTACT) && CurrentActor->state > ACTOR_STATE_READY &&
            CurrentActor->state != ACTOR_STATE_JUMP && CurrentActor->state != ACTOR_STATE_CROUCH)
            CurrentActorVelocity->vx = CurrentActorVelocity->vz = 0;
        if (CurrentActorVelocity->vy < 0)
            CurrentActorVelocity->vy = 0;
    }
#if TRIAL_ACTOR_CONTROLS
    else if (CurrentActor == PlayerActor)
    {
        switch (CurrentActorMotion->action)
        {
        case ACTOR_ACTION_NORMAL_IDLE:
        case ACTOR_ACTION_READY_IDLE:
        case ACTOR_ACTION_CROUCH_IDLE:
        case ACTOR_ACTION_CROUCH_FORWARD:
        case ACTOR_ACTION_CROUCH_BACKWARD:
        case ACTOR_ACTION_CROUCH_RIGHT:
        case ACTOR_ACTION_CROUCH_LEFT:
            result = ProbeTerrain(CurrentActorPosition->vx,
                                  CurrentActorPosition->vy - 490,
                                  CurrentActorPosition->vz,
                                  CurrentActor->width + 30, 0)->blocked;
            if (result)
            {
                CurrentActorPosition->vx += TerrainEscapeDirections[result][0] * 64;
                CurrentActorPosition->vz += TerrainEscapeDirections[result][1] * 64;
                CurrentActorVelocity->vx = CurrentActorVelocity->vz = 0;
            }
            break;
        }
    }
#endif
    if (CurrentActor->health < 0)
        return;
    switch (CurrentActor->kind)
    {
    case ACTOR_KIND_BEAR:
    case ACTOR_KIND_SHARK:
    case ACTOR_KIND_TIGER:
        body = &CurrentActor->model->parts[1];
        break;
    }
    NextModelCollision(0, 0);
    result = 1;
    /* Keep the iterator's full result; sign tests and record indexing narrow
     * to short, while hit_collision receives its original low byte. */
    while ((short)(index = NextModelCollision(body, -1)) >= 0)
    {
        flags = ActorCollisions[(short)index].offset.flags;
        if (flags & COLLISION_WEAPON)
        {
            if (!(CurrentActor->flags & ACTOR_ATTACK_CONTACT) || !(flags & COLLISION_OBJECT))
            {
                CurrentActor->hit_collision = index;
                CurrentActor->flags |= ACTOR_ATTACK_CONTACT;
            }
        }
        else if (flags & COLLISION_BODY)
        {
            other = ActorCollisions[(short)index].owner;
            if (CurrentActorMotion->action == ACTOR_ACTION_DEATH_DRAGGED)
                continue;
            CurrentActor->flags |= ACTOR_SOLID_CONTACT;
            CurrentActorPosition->vx -= (CurrentCollisionDistance.vx >= 0
                                        ? (short)CurrentActor->width : -(short)CurrentActor->width) / 8;
            CurrentActorPosition->vz -= (CurrentCollisionDistance.vz >= 0
                                        ? (short)CurrentActor->width : -(short)CurrentActor->width) / 8;
            TurnAwayFromContact(CurrentCollisionDistance.vx, CurrentCollisionDistance.vz);
            if (CurrentActor->state < ACTOR_STATE_CROUCH &&
                (unsigned short)other->motion.action - (unsigned int)ACTOR_ACTION_HURT_LAUNCH_BACKWARD < 2)
            {
                PlayActorVoice(CurrentActor, (rand() & 1) + ACTOR_VOICE_HURT);
                CurrentActorMotion->action = -1;
                /* Retail also uses this angle as the later prop-response gate. */
                result = GetDirection(other->position->vx - CurrentActorPosition->vx,
                                      other->position->vz - CurrentActorPosition->vz,
                                      CurrentActorRotation->vy);
                if (abs(result) < 1024)
                {
                    ChangeCurrentActorAction(ACTOR_ACTION_HURT_LAUNCH_BACKWARD, 0);
                    CurrentActorRotation->vy = result + CurrentActorRotation->vy;
                    GetMoveSpeed(CurrentActorVelocity, -100, 0, CurrentActorRotation->vy);
                }
                else
                {
                    ChangeCurrentActorAction(ACTOR_ACTION_HURT_LAUNCH_FORWARD, 0);
                    CurrentActorRotation->vy += 2048;
                    CurrentActorRotation->vy = result + CurrentActorRotation->vy;
                    GetMoveSpeed(CurrentActorVelocity, 100, 0, CurrentActorRotation->vy);
                }
                if ((CurrentActor->health -= 5) < 0)
                    CurrentActor->health = 0;
            }
            if (CurrentActorVelocity->vx != 0 || CurrentActorVelocity->vz != 0)
                UpdateActorVelocity(1);
            if (other == PlayerActor)
                CurrentActor->flags |= ACTOR_PLAYER_CONTACT;
        }
        else if (!(flags & COLLISION_NON_SOLID))
        {
            SVECTOR *extent;

            if (CurrentCollisionDistance.vy > 0 &&
                abs(CurrentCollisionDistance.vx) < (extent = &ActorCollisions[(short)index].size)->vx &&
                abs(CurrentCollisionDistance.vz) < extent->vz)
            {
                if ((CurrentActor->state != ACTOR_STATE_JUMP && CurrentActorMotion->action != ACTOR_ACTION_GRAPPLE_PULL) ||
                    (CurrentActorMotion->count > 5 && abs(CurrentCollisionDistance.vy) <= (short)CurrentActor->height / 2))
                {
                    CurrentActor->flags = (CurrentActor->flags & ~ACTOR_AIRBORNE) | ACTOR_FLOOR_CONTACT;
                    CurrentActorPosition->vy = terrain->floor = CollisionTop(index);
                    terrain->height = (short)CurrentActor->height;
                    CurrentActorVelocity->vy = 0;
                    result = 0;
                }
            }
            else if (result == 0)
            {
                CurrentActor->flags |= ACTOR_SOLID_CONTACT;
                CurrentActorPosition->vx -= (CurrentCollisionDistance.vx >= 0
                                            ? (short)CurrentActor->width : -(short)CurrentActor->width) / 8;
                CurrentActorPosition->vz -= (CurrentCollisionDistance.vz >= 0
                                            ? (short)CurrentActor->width : -(short)CurrentActor->width) / 8;
                TurnAwayFromContact(CurrentCollisionDistance.vx, CurrentCollisionDistance.vz);
                if (CurrentActorVelocity->vx != 0 || CurrentActorVelocity->vz != 0)
                    UpdateActorVelocity(1);
            }
        }
    }
}
