#include "actor_control.h"
#include "camera.h"
#include "model_draw.h"

int abs(int value);

#if TRIAL_ACTOR_CONTROLS
#define ACTOR_RETIRE_DISTANCE 6000
#else
#define ACTOR_RETIRE_DISTANCE 12000
#endif

void UpdateActorActivation(void)
{
    Actor *groups[2][36];
    VECTOR eye;
    short counts[2];
    Actor *actor;
    VECTOR *home, *look;
    short i, j, quota;
    int group, value, view_range, outer_range;
    /* Main fixes this policy at zero; trial selects it after partitioning. */
    int mode = 0;

    eye = *(VECTOR *)&CameraReferenceView;
    if (GameTick % 30 != 0)
        return;
    i = (0x12c78 - DrawPacketBytes) / 5000 - 1;
    view_range = ModelDepthLimit * 16;
    outer_range = view_range + 4000;
    if (ActiveActorLimit < 8 && ActiveActorLimit < i)
        ActiveActorLimit++;
    else if (ActiveActorLimit > 4 && ActiveActorLimit > i)
        ActiveActorLimit--;

    counts[0] = counts[1] = 0;
    for (i = 0; i < ActorCount; i++) {
        actor = Actors[i];
        /* ACTOR_SUSPENDED is bit three; preserve the original two-step test. */
        group = actor->flags >> 3;
        group &= 1;
        groups[group][counts[group]++] = actor;
    }
    /* Retire corpses first; consider living suspended actors first. */
    for (i = 0, j = counts[0] - 1; i < j; i++, j--) {
        while (groups[0][i]->health == 0 && i < j)
            i++;
        while (groups[0][j]->health != 0 && i < j)
            j--;
        if (i < j) {
            actor = groups[0][i];
            groups[0][i] = groups[0][j];
            groups[0][j] = actor;
        }
    }
    for (i = 0, j = counts[1] - 1; i < j; i++, j--) {
        while (groups[1][i]->health != 0 && i < j)
            i++;
        while (groups[1][j]->health == 0 && i < j)
            j--;
        if (i < j) {
            actor = groups[1][i];
            groups[1][i] = groups[1][j];
            groups[1][j] = actor;
        }
    }
#if TRIAL_ACTOR_CONTROLS
    if (CameraActor->state != ACTOR_STATE_ATTACK) {
        for (j = 0, i = 0; i < counts[0]; i++)
            if (groups[0][i]->health == 0)
                j++;
        if (j > counts[0] / 2)
            mode = 1;
        else if (counts[0] < 5)
            mode = 2;
    }
#endif
    if (mode == 1)
        quota = ActiveActorLimit - 4;
    else
        quota = counts[0] - ActiveActorLimit;
    for (i = 0; i < counts[0]; i++) {
        actor = groups[0][i];
        if (actor == CameraActor ||
#if TRIAL_ACTOR_CONTROLS
            (actor->kind & 0xf0) == 0x10 ||
#else
            (actor->kind & 0x5e) == 0x5e ||
#endif
            (actor->kind & 0x80))
            continue;
        group = 0;
        if (abs(actor->position->vy - eye.vy) < view_range) {
            value = GetHorizontalDistance(actor->position, &eye);
            if (value >= outer_range)
                group = 1;
            else if (quota > 0 && !(actor->flags & ACTOR_VISIBLE) &&
                     (value > ACTOR_RETIRE_DISTANCE ||
                      (actor->health == 0 && actor->motion.loop == MOTION_LOOP_CORPSE))) {
                group = 1;
                quota--;
            }
        }
        if (group) {
            home = &actor->home;
            if (actor->health == 0)
                actor->home = *actor->position;
            else if (GetHorizontalDistance(home, &eye) > outer_range) {
                actor->position->vx = home->vx;
                actor->position->vy = home->vy;
                actor->position->vz = home->vz;
                actor->previous = *actor->position;
                value = (actor->flags & ACTOR_WEAPON_DRAWN) << 2;
                SetActorAction(actor, value, 1);
                actor->thinking.patrol.wait = 1;
                actor->thinking.patrol.index = 0;
            }
            actor->flags |= ACTOR_SUSPENDED;
            SetActorWeapon(actor, WEAPON_REMOVE_CONTACTS);
            SetActorCollision(actor, 0);
        }
    }
    if (mode)
        quota = 4;
    else
        quota = ActiveActorLimit - counts[0];
    if (quota > 0) {
        look = (VECTOR *)&CameraReferenceView.vrx;
        j = GetDirection(look->vx - CameraReferenceView.vpx,
                         look->vz - CameraReferenceView.vpz, 0);
    }
    for (i = 0; i < counts[1]; i++) {
        actor = groups[1][i];
        if (abs(actor->position->vy - eye.vy) >= view_range)
            continue;
        group = 0;
        value = GetHorizontalDistance(actor->position, &eye);
#if TRIAL_ACTOR_CONTROLS
        if (value < outer_range && value >= view_range) {
            if (ActorCount < 12)
                group = 1;
            else if (counts[0] < ActiveActorLimit + 1) {
                group = 1;
                counts[0]++;
            }
        }
#else
        if (value < outer_range && value >= view_range)
            group = 1;
#endif
        else if (quota > 0 && actor->health != 0 && value > ACTOR_RETIRE_DISTANCE) {
            value = GetDirection(actor->position->vx - eye.vx,
                                 actor->position->vz - eye.vz, j);
            if (abs(value) > 1024) {
                group = 1;
                quota--;
            }
        }
        if (group) {
            actor->flags &= ~ACTOR_SUSPENDED;
            if (actor->health > 0)
                SetActorWeapon(actor, WEAPON_ADD_CONTACTS);
            SetActorCollision(actor, 1);
            PlayMotion(&actor->motion, 0);
        }
    }
}
