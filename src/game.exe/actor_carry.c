#include "actor_control.h"

void StartCurrentActorCarry(void)
{
    enum { BODY_DRAG_REACH = 1500 };
    Actor *body;
    ModelInstance *model;
    int part;

    /* Test only the nearest actor; rejection does not search for another body.
     * The category threshold rejects civilians and every higher-numbered group. */
    if (CurrentActor != PlayerActor || !(body = FindActor(CurrentActor, BODY_DRAG_REACH)) ||
        (body->kind & ACTOR_KIND_GROUP_MASK) >= ACTOR_KIND_GROUP_CIVILIAN || body->terrain.blocked ||
        body->terrain.steps.all || (body->terrain.material & TERRAIN_CLASS_MASK) ||
        ((CurrentActor->flags & ACTOR_WEAPON_DRAWN) && CurrentActor->kind < ACTOR_KIND_TATSUMARU))
        return;
    model = body->model;
    for (part = 1; part < model->header->part_count; part++)
    {
        if (!model->parts[part].coord.super)
            return;
    }
    if (!body->health && body->motion.loop == MOTION_LOOP_CORPSE && body->state == ACTOR_STATE_DEATH)
    {
        RumbleActor(CurrentActor, 2, 1);
        CurrentAction = ACTOR_ACTION_READY_DRAG_BODY;
        CurrentActionSpeed = 1;
        PlayerActor->target = body;
        body->target = PlayerActor;
    }
}
