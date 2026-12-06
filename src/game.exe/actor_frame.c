#include "actor.h"
#include "model_draw.h"
#include "scratchpad.h"

void UpdateAndDrawActors(void)
{
    TrailPoint point;
    Actor *actor;
    WeaponDefinition *weapon;
    GsCOORDINATE2 *coordinate;
    SVECTOR *projected;
    int i, trail_index, part_mask;

    VisibleActorCount = 0;
    for (i = 0; i < ActorCount;)
        UpdateActor(Actors[i++]);
    for (i = 0; i < VisibleActorCount; i++) {
        actor = VisibleActors[i];
        if (actor == PlayerActor) {
            if (actor->state == ACTOR_STATE_LEDGE || actor->motion.action == ACTOR_ACTION_WATER_CLIMB_OUT)
                ModelOrderingBias = -10;
            ModelDrawMode = MODEL_DRAW_TEXTURED | MODEL_DRAW_SKIP_OBJECT_CHECKS;
        } else
            ModelDrawMode = MODEL_DRAW_FADED | MODEL_DRAW_SKIP_OBJECT_CHECKS;
        DrawModelInstance(actor->model);
        if (actor->health > 0 && (actor->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_ANIMAL) {
            SetScratchpadStack((void *)0x1f8003fc);
            DrawActorShadow(actor);
            ResetScratchpadStack();
        }
        ModelDrawMode = MODEL_DRAW_FADED | MODEL_DRAW_SKIP_OBJECT_CHECKS | MODEL_DRAW_SKIP_VERTEX_CLIP;
        if (actor->weapons[ACTOR_WEAPON_PRIMARY])
            DrawModelInstance(actor->weapons[ACTOR_WEAPON_PRIMARY]);
        if (actor->weapons[ACTOR_WEAPON_SECONDARY])
            DrawModelInstance(actor->weapons[ACTOR_WEAPON_SECONDARY]);
        if (actor->weapons[ACTOR_WEAPON_EXTRA])
            DrawModelInstance(actor->weapons[ACTOR_WEAPON_EXTRA]);
        ModelOrderingBias = 0;
        if (actor->state == ACTOR_STATE_ATTACK) {
            trail_index = 0;
            weapon = actor->weapon;
            part_mask = AttackDefinitions[actor->attack_index].part_mask;
            /* Skipped weapon definitions do not consume a trail slot. */
            do {
                if (weapon->radius != 0 && actor->weapon_trails[trail_index] != 0 &&
                    ((part_mask >> weapon->part) & 1)) {
                    coordinate = &actor->model->parts[weapon->part].coord;
                    projected = GetModelScreenPoint(coordinate, (SVECTOR *)weapon->trail_start);
                    point.x0 = projected->vx;
                    point.y0 = projected->vy;
                    projected = GetModelScreenPoint(coordinate, (SVECTOR *)weapon->trail_end);
                    point.x1 = projected->vx;
                    point.y1 = projected->vy;
                    point.depth = projected->vz;
                    UpdateWeaponTrail(actor->weapon_trails[trail_index++], &point);
                }
                weapon++;
            } while (weapon->kind == actor->weapon->kind);
        }
    }
}
