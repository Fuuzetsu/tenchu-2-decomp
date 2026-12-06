#include "actor.h"
#include "model_draw.h"
#include "terrain.h"

int abs(int value);

void UpdateActor(Actor *actor)
{
    ModelInstance *model;
    VECTOR *feet;
    short result, pitch, foot;
    int magnitude;
    ModelPart *head;

    CurrentActor = actor;
    if (actor->flags & ACTOR_SUSPENDED)
        return;
    CurrentActorPosition = actor->position;
    CurrentActorRotation = actor->rotation;
    CurrentActorVelocity = &actor->velocity;
    CurrentActorMotion = &actor->motion;
    model = actor->model;
    if (actor != PlayerActor && actor->health != 0)
    {
        switch (CurrentMap)
        {
        case GAME_MAP_TRAINING_VILLAGE:
        case GAME_MAP_DEMON_MOUNTAIN:
        case GAME_MAP_CHERRY_TREE_HILL:
        case GAME_MAP_BAMBOO_FOREST:
            break;
        default:
            if (CurrentActorMotion->action != ACTOR_ACTION_JUMP_LONG &&
                !(CurrentActor->terrain.material & TERRAIN_CLASS_MASK))
                TerrainAvoidWater = 1;
            break;
        }
    }
    UpdateCurrentActorPhysics();
    TerrainAvoidWater = 0;
    UpdateCurrentActorInput();
    DispatchCurrentActorState();
    UpdateModelPart(&model->root);
    if (CurrentActor == PlayerActor)
    {
        PlayerTravel += SquareRoot0(CurrentActorVelocity->vx * CurrentActorVelocity->vx +
                                    CurrentActorVelocity->vy * CurrentActorVelocity->vy +
                                    CurrentActorVelocity->vz * CurrentActorVelocity->vz);
        if (PlayerTravel > PLAYER_TRAVEL_EFFORT_STEP)
        {
            MissionStats->effort++;
            PlayerTravel %= PLAYER_TRAVEL_EFFORT_STEP;
        }
        result = 1;
    }
    else
    {
        if (ProjectModelPoint(&model->parts[0].coord, 0) < 0)
        {
            if (CurrentActor->state == ACTOR_STATE_TRANSITION ||
                CurrentActor->state == ACTOR_STATE_ATTACK ||
                CurrentActor->state == ACTOR_STATE_HURT ||
                CurrentActor->state == ACTOR_STATE_DEATH)
                result = -1;
            else
                result = 0;
        }
        else
            result = 1;
    }
    /* Offscreen states with result -1 still need their pose updated. */
    PlayMotion(CurrentActorMotion, result == 0);
    if (result != 1)
    {
        CurrentActor->flags &= ~ACTOR_VISIBLE;
        return;
    }
    VisibleActors[VisibleActorCount++] = CurrentActor;
    CurrentActor->flags |= ACTOR_VISIBLE;
    if (actor->health == 0 || (actor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL)
        return;

    if (CurrentActor->state == ACTOR_STATE_WATER || CurrentActor->kind == ACTOR_KIND_NINJA_DOG)
        foot = 11;
    else
        foot = 14;
    feet = CurrentActor->foot_points;
    feet[0] = *GetModelWorldPoint(&model->parts[8].coord, 0);
    feet[1] = *GetModelWorldPoint(&model->parts[foot].coord, 0);
    switch (CurrentActor->terrain.material & TERRAIN_CLASS_MASK)
    {
    case TERRAIN_WATER:
        feet[0].vy = feet[1].vy = CurrentWaterBottom - 400;
        break;
    case TERRAIN_SUBMERGED:
        break;
    default:
        feet[0].vy -= 500;
        feet[1].vy -= 500;
        break;
    }
    feet[0].pad = GetTerrainHeight(feet[0].vx, feet[0].vy, feet[0].vz, 1);
    feet[1].pad = GetTerrainHeight(feet[1].vx, feet[1].vy, feet[1].vz, 1);

    if (CurrentActor == PlayerActor)
    {
        actor = TrackedActor;
        if (!actor)
            return;
        if (actor->motion.loop == MOTION_LOOP_CORPSE || !(actor->flags & ACTOR_VISIBLE))
        {
            head = &model->parts[2];
            model->parts[2].rotation.vy = 0;
            head->rotation.vx = 0;
            UpdateModelPart(head);
            TrackedActor = 0;
            return;
        }
        switch (CurrentActor->state)
        {
        case ACTOR_STATE_NORMAL:
        case ACTOR_STATE_READY:
        case ACTOR_STATE_LEDGE:
            goto track;
        case ACTOR_STATE_ATTACK:
            if (CurrentActorMotion->action > ACTOR_ACTION_STEALTH_BASE - 1)
                return;
            goto track;
        }
    }
    actor = CurrentActor->target;
    if (!actor || (CurrentActor->flags & (ACTOR_STATUS_MASK | ACTOR_AWARENESS_MASK)) != ACTOR_AWARENESS_COMBAT ||
        (CurrentActor->state != ACTOR_STATE_READY && CurrentActor->state != ACTOR_STATE_ATTACK))
        return;
track:
    result = model->parts[0].rotation.vy + model->parts[1].rotation.vy;
    result = GetDirection(actor->position->vx - CurrentActorPosition->vx,
                         actor->position->vz - CurrentActorPosition->vz,
                         (short)(CurrentActorRotation->vy + result));
    magnitude = abs(result);
    if (magnitude < 1800)
    {
        head = &model->parts[2];
        if (magnitude > 900)
            head->rotation.vy = magnitude * 900 / result;
        else
            head->rotation.vy = result;
        pitch = (actor->position->vy - CurrentActorPosition->vy) / 2;
        if (pitch != 0)
        {
            head->rotation.vx = pitch < -500 ? -500 : pitch > 100 ? 100 : pitch;
        }
        UpdateModelPart(head);
    }
}
