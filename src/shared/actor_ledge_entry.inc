#include "actor_control.h"
#if !TRIAL_LEDGE_ENTRY
#include "save_state.h"
#endif

int abs(int value);
void *memset(void *destination, int value, unsigned int size);

short ControlCurrentActorLedge(void)
{
    enum {
        LEDGE_SAMPLE_COUNT = 3,
        LEDGE_EDGE_SEARCH_STEPS = 15,
        LEDGE_PROBE_RISE = 2300,
        LEDGE_REACH = 2000,
        LEDGE_SHORT_REACH = 1800,
        LEDGE_SHORT_ACTOR_HEIGHT = 1600,
        LEDGE_HEIGHT_TOLERANCE = 400
    };
    /* Trial uses this record for existing-hang terrain effects. Both builds
     * retain its declaration and the original stack layout. */
    TerrainProbe probe;
    SVECTOR offset;
    int floors[LEDGE_SAMPLE_COUNT];
    int width = (short)CurrentActor->width / 4;
    TerrainNode *center = 0;
    int sample_y, floor, reach, angle, valid, i;

    if (CurrentActor->health <= 0 || CurrentActor->state == ACTOR_STATE_HURT ||
        CurrentAction == ACTOR_ACTION_JUMP_WALL_REBOUND ||
        CurrentAction == ACTOR_ACTION_JUMP_BACKWARD)
        return LEDGE_GRIP_NONE;
    if (CurrentActor->terrain.height < (short)CurrentActor->height)
        return LEDGE_GRIP_NONE;
    if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL ||
        CurrentActor->kind == ACTOR_KIND_KIKU || CurrentActor->kind == ACTOR_KIND_NINJA_DOG)
        return LEDGE_GRIP_NONE;

    sample_y = CurrentActorPosition->vy - LEDGE_PROBE_RISE;
    floor = GetTerrainHeight(CurrentActorPosition->vx, sample_y,
                             CurrentActorPosition->vz, TERRAIN_HEIGHT_UNCACHED);
    if (floor == TERRAIN_MISSING || floor <= CurrentActorPosition->vy)
        return LEDGE_GRIP_NONE;
    reach = LEDGE_REACH;
#if TRIAL_LEDGE_ENTRY
    /* Trial only grabs cardinal ledges; there is no diagonal retry. */
    angle = (CurrentActorRotation->vy + 512) & 0xc00;
#else
    angle = (CurrentActorRotation->vy + 256) & 0xe00;
#endif
    if ((short)CurrentActor->height < LEDGE_SHORT_ACTOR_HEIGHT)
        reach = LEDGE_SHORT_REACH;
    valid = 0;

    if (CurrentActor->state != ACTOR_STATE_LEDGE)
    {
        for (i = 0; i < LEDGE_SAMPLE_COUNT; i++)
        {
#if TRIAL_LEDGE_ENTRY
            GetMoveSpeed(&offset, width * (i == 1 ? 7 : 9), 0,
                         angle + (i - 1) * 448);
#else
            SVECTOR *sample_offset = &offset;

            GetMoveSpeed(sample_offset, width * (i == 1 ? 7 : 9), 0,
                         angle + (i - 1) * 448);
#endif
            floors[i] = GetTerrainHeight(CurrentActorPosition->vx + offset.vx, sample_y,
                                         CurrentActorPosition->vz + offset.vz,
                                         TERRAIN_HEIGHT_UNCACHED);
            if (floors[i] != TERRAIN_MISSING &&
                abs(floors[i] - (CurrentActorPosition->vy - reach)) <= LEDGE_HEIGHT_TOLERANCE &&
#if TRIAL_LEDGE_ENTRY
                (!(TerrainMaterial & TERRAIN_CLASS_MASK) ||
                 (TerrainMaterial & TERRAIN_CLASS_MASK) == TERRAIN_EFFECT) &&
#else
                !(TerrainMaterial & TERRAIN_CLASS_MASK) &&
#endif
                !TerrainLedgeTransitions[((TerrainMaterial >> 12) & 3) +
                                         ((CurrentActor->terrain.material >> 10) & 12)])
                valid++;
            if (i == 1)
                center = TerrainCurrentNode;
        }
#if TRIAL_LEDGE_ENTRY
        if (valid != LEDGE_SAMPLE_COUNT)
            return LEDGE_GRIP_NONE;
#else
        if (valid != LEDGE_SAMPLE_COUNT && (angle & 0x200))
        {
            center = 0;
            valid = 0;
            angle = (CurrentActorRotation->vy + 512) & 0xc00;
            /* The cardinal retry deliberately discards the centre node. */
            for (i = 0; i < LEDGE_SAMPLE_COUNT; i++)
            {
                SVECTOR *sample_offset = &offset;

                GetMoveSpeed(sample_offset, width * (i == 1 ? 7 : 9), 0,
                             angle + (i - 1) * 448);
                floors[i] = GetTerrainHeight(CurrentActorPosition->vx + offset.vx, sample_y,
                                             CurrentActorPosition->vz + offset.vz,
                                             TERRAIN_HEIGHT_UNCACHED);
                if (floors[i] != TERRAIN_MISSING &&
                    abs(floors[i] - (CurrentActorPosition->vy - reach)) <= LEDGE_HEIGHT_TOLERANCE &&
                    !(TerrainMaterial & TERRAIN_CLASS_MASK) &&
                    !TerrainLedgeTransitions[((TerrainMaterial >> 12) & 3) +
                                             ((CurrentActor->terrain.material >> 10) & 12)])
                    valid++;
            }
        }
        else if (valid == 2 && !(angle & 0x200) && center &&
                 (floors[0] > CurrentActorPosition->vy || floors[2] > CurrentActorPosition->vy) &&
                 center->coverage_mask == TERRAIN_COVERAGE_FULL && center->x2 - center->x1 >= 200 &&
                 center->z2 - center->z1 >= 200)
            valid = LEDGE_SAMPLE_COUNT;

        if (floors[1] == TERRAIN_MISSING || valid != LEDGE_SAMPLE_COUNT)
            return LEDGE_GRIP_NONE;
#endif
        if (center)
        {
            valid = angle & 0x400;
            switch (center->material & TERRAIN_SHAPE_MASK)
            {
            case TERRAIN_SLOPE_X:
                if (!valid)
                    return LEDGE_GRIP_NONE;
                break;
            case TERRAIN_SLOPE_Z:
                if (valid)
                    return LEDGE_GRIP_NONE;
                break;
            }
        }
        else if (floors[0] != floors[2])
            return LEDGE_GRIP_NONE;
    }
    else
    {
        GetMoveSpeed(&offset, width * 5, 0, angle);
        floor = GetTerrainHeight(CurrentActorPosition->vx + offset.vx, sample_y,
                                 CurrentActorPosition->vz + offset.vz,
                                 TERRAIN_HEIGHT_UNCACHED);
#if TRIAL_LEDGE_ENTRY
        if (floor == TERRAIN_MISSING)
            return LEDGE_GRIP_NONE;
        memset(&probe, 0, sizeof(probe));
        probe.floor = CurrentActorPosition->vy;
        probe.height = (short)CurrentActor->height;
        probe.material = TerrainMaterial;
        /* Existing hangs report an effect before testing material eligibility. */
        valid = GetTerrainEffect(&probe) >= 0 ? LEDGE_GRIP_TERRAIN_EFFECT : LEDGE_GRIP_VALID;
        if (abs(floor - (CurrentActorPosition->vy - reach)) > LEDGE_HEIGHT_TOLERANCE ||
            ((TerrainMaterial & TERRAIN_CLASS_MASK) && (TerrainMaterial & TERRAIN_CLASS_MASK) != TERRAIN_EFFECT) ||
            TerrainLedgeTransitions[((TerrainMaterial >> 12) & 3) +
                                    ((CurrentActor->terrain.material >> 10) & 12)])
            return LEDGE_GRIP_NONE;
        CurrentActorPosition->vy = floor + (short)CurrentActor->height;
        return valid;
#else
        if (floor == TERRAIN_MISSING ||
            abs(floor - (CurrentActorPosition->vy - reach)) > LEDGE_HEIGHT_TOLERANCE ||
            (TerrainMaterial & TERRAIN_CLASS_MASK) ||
            TerrainLedgeTransitions[((TerrainMaterial >> 12) & 3) +
                                    ((CurrentActor->terrain.material >> 10) & 12)])
            return LEDGE_GRIP_NONE;
        CurrentActorPosition->vy = floor + (short)CurrentActor->height;
        return LEDGE_GRIP_VALID;
#endif
    }

    for (i = 0; i < LEDGE_EDGE_SEARCH_STEPS; i++)
    {
        GetMoveSpeed(&offset, width * (i + 2), 0, angle);
        floor = GetTerrainHeight(CurrentActorPosition->vx + offset.vx, sample_y,
                                 CurrentActorPosition->vz + offset.vz,
                                 TERRAIN_HEIGHT_UNCACHED);
        if (floor == TERRAIN_MISSING || floor < CurrentActorPosition->vy)
            break;
    }
    if (i >= LEDGE_EDGE_SEARCH_STEPS || floor == TERRAIN_MISSING ||
        floor + (short)CurrentActor->height >= CurrentActorPosition->vy)
        return LEDGE_GRIP_NONE;

#if TRIAL_LEDGE_ENTRY
    /* A farther probe must be present and no lower than the first edge. */
    sample_y = GetTerrainHeight(CurrentActorPosition->vx + offset.vx * 2, sample_y,
                                CurrentActorPosition->vz + offset.vz * 2,
                                TERRAIN_HEIGHT_UNCACHED);
    if (sample_y == TERRAIN_MISSING || sample_y > floor)
        return LEDGE_GRIP_NONE;
#endif
    CurrentActorRotation->vy = angle;
    GetMoveSpeed(&offset, width * (i - 2), 0, angle);
    CurrentAction = ACTOR_ACTION_LEDGE_CATCH;
    CurrentActionSpeed = -1;
    CurrentActorPosition->vx += offset.vx;
    CurrentActorPosition->vz += offset.vz;
    CurrentActorPosition->vy = floor + (short)CurrentActor->height;
    ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
    PlayActorVoice(CurrentActor, ACTOR_SOUND_LEDGE);
    RumbleActor(CurrentActor, 2, 1);
#if !TRIAL_LEDGE_ENTRY
    if (StoryState == 0 && CurrentMap == GAME_MAP_FINAL_DAWN && CurrentActorPosition->vx / 1000 == 0 &&
        CurrentActorPosition->vz / 1000 == -112)
    {
        StoryState = 1;
        SaveState->game_flags |= GAME_FLAG_POWER_ATTACK;
        PlayActorSound(0, 1);
    }
#endif
    return LEDGE_GRIP_VALID;
}
