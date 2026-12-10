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
    enum {
        ACTIVE_GROUP, SUSPENDED_GROUP, GROUP_COUNT,
        GROUP_CAPACITY = 36,
        UPDATE_PERIOD = 30,
        ACTOR_PACKET_BYTES = 5000,
        PACKET_TARGET = DRAW_BUFFER_BYTES - ACTOR_PACKET_BYTES,
        OUTER_MARGIN = 4000,
        TRIAL_SPARSE_ACTOR_COUNT = 12
    };
    enum {
        ACTIVATE_BY_BUDGET,
        ACTIVATE_MANY_CORPSES,
        ACTIVATE_FEW_ACTIVE
    };
    Actor *groups[GROUP_COUNT][GROUP_CAPACITY];
    VECTOR eye;
    short counts[GROUP_COUNT];
    Actor *actor;
    VECTOR *home, *look;
    short i, j, quota;
    int selection, distance, action, view_range, outer_range;
    /* Campaign uses the packet budget; trial can request four replacements. */
    int policy = ACTIVATE_BY_BUDGET;

    eye = *CameraEyeVector(&CameraReferenceView);
    if (GameTick % UPDATE_PERIOD != 0)
        return;
    i = (PACKET_TARGET - DrawPacketBytes) / ACTOR_PACKET_BYTES - 1;
    view_range = ModelDepthLimit * 16;
    outer_range = view_range + OUTER_MARGIN;
    if (ActiveActorLimit < ACTOR_ACTIVE_MAX && ActiveActorLimit < i)
        ActiveActorLimit++;
    else if (ActiveActorLimit > ACTOR_ACTIVE_MIN && ActiveActorLimit > i)
        ActiveActorLimit--;

    counts[ACTIVE_GROUP] = counts[SUSPENDED_GROUP] = 0;
    for (i = 0; i < ActorCount; i++) {
        actor = Actors[i];
        /* ACTOR_SUSPENDED is bit three; preserve the original two-step test. */
        selection = actor->flags >> 3;
        selection &= 1;
        groups[selection][counts[selection]++] = actor;
    }
    /* Retire corpses first; consider living suspended actors first. */
    for (i = 0, j = counts[ACTIVE_GROUP] - 1; i < j; i++, j--) {
        while (groups[ACTIVE_GROUP][i]->health == 0 && i < j)
            i++;
        while (groups[ACTIVE_GROUP][j]->health != 0 && i < j)
            j--;
        if (i < j) {
            actor = groups[ACTIVE_GROUP][i];
            groups[ACTIVE_GROUP][i] = groups[ACTIVE_GROUP][j];
            groups[ACTIVE_GROUP][j] = actor;
        }
    }
    for (i = 0, j = counts[SUSPENDED_GROUP] - 1; i < j; i++, j--) {
        while (groups[SUSPENDED_GROUP][i]->health != 0 && i < j)
            i++;
        while (groups[SUSPENDED_GROUP][j]->health == 0 && i < j)
            j--;
        if (i < j) {
            actor = groups[SUSPENDED_GROUP][i];
            groups[SUSPENDED_GROUP][i] = groups[SUSPENDED_GROUP][j];
            groups[SUSPENDED_GROUP][j] = actor;
        }
    }
#if TRIAL_ACTOR_CONTROLS
    if (CameraActor->state != ACTOR_STATE_ATTACK) {
        for (j = 0, i = 0; i < counts[ACTIVE_GROUP]; i++)
            if (groups[ACTIVE_GROUP][i]->health == 0)
                j++;
        if (j > counts[ACTIVE_GROUP] / 2)
            policy = ACTIVATE_MANY_CORPSES;
        else if (counts[ACTIVE_GROUP] < ACTOR_ACTIVE_MIN + 1)
            policy = ACTIVATE_FEW_ACTIVE;
    }
#endif
    if (policy == ACTIVATE_MANY_CORPSES)
        quota = ActiveActorLimit - ACTOR_ACTIVE_MIN;
    else
        quota = counts[ACTIVE_GROUP] - ActiveActorLimit;
    for (i = 0; i < counts[ACTIVE_GROUP]; i++) {
        actor = groups[ACTIVE_GROUP][i];
        if (actor == CameraActor ||
#if TRIAL_ACTOR_CONTROLS
            (actor->kind & 0xf0) == 0x10 ||
#else
            (actor->kind & 0x5e) == 0x5e ||
#endif
            (actor->kind & 0x80))
            continue;
        selection = 0;
        if (abs(actor->position->vy - eye.vy) < view_range) {
            distance = GetHorizontalDistance(actor->position, &eye);
            if (distance >= outer_range)
                selection = 1;
            else if (quota > 0 && !(actor->flags & ACTOR_VISIBLE) &&
                     (distance > ACTOR_RETIRE_DISTANCE ||
                      (actor->health == 0 && actor->motion.loop == MOTION_LOOP_CORPSE))) {
                selection = 1;
                quota--;
            }
        }
        if (selection) {
            home = &actor->home;
            if (actor->health == 0)
                actor->home = *actor->position;
            else if (GetHorizontalDistance(home, &eye) > outer_range) {
                actor->position->vx = home->vx;
                actor->position->vy = home->vy;
                actor->position->vz = home->vz;
                actor->previous = *actor->position;
                /* Weapon-drawn bit 0x40 becomes the ready action 0x100;
                 * otherwise this selects normal idle without changing flags. */
                action = (actor->flags & ACTOR_WEAPON_DRAWN) << 2;
                SetActorAction(actor, action, 1);
                actor->thinking.patrol.wait = 1;
                actor->thinking.patrol.index = 0;
            }
            actor->flags |= ACTOR_SUSPENDED;
            SetActorWeapon(actor, WEAPON_REMOVE_CONTACTS);
            SetActorCollision(actor, 0);
        }
    }
    if (policy)
        quota = ACTOR_ACTIVE_MIN;
    else
        quota = ActiveActorLimit - counts[ACTIVE_GROUP];
    if (quota > 0) {
        look = (VECTOR *)&CameraReferenceView.vrx;
        j = GetDirection(look->vx - CameraReferenceView.vpx,
                         look->vz - CameraReferenceView.vpz, 0);
    }
    for (i = 0; i < counts[SUSPENDED_GROUP]; i++) {
        actor = groups[SUSPENDED_GROUP][i];
        if (abs(actor->position->vy - eye.vy) >= view_range)
            continue;
        selection = 0;
        distance = GetHorizontalDistance(actor->position, &eye);
#if TRIAL_ACTOR_CONTROLS
        if (distance < outer_range && distance >= view_range) {
            if (ActorCount < TRIAL_SPARSE_ACTOR_COUNT)
                selection = 1;
            else if (counts[ACTIVE_GROUP] < ActiveActorLimit + 1) {
                selection = 1;
                counts[ACTIVE_GROUP]++;
            }
        }
#else
        if (distance < outer_range && distance >= view_range)
            selection = 1;
#endif
        else if (quota > 0 && actor->health != 0 && distance > ACTOR_RETIRE_DISTANCE) {
            /* Behind the camera: distance now measures signed yaw separation. */
            distance = GetDirection(actor->position->vx - eye.vx,
                                 actor->position->vz - eye.vz, j);
            if (abs(distance) > 1024) {
                selection = 1;
                quota--;
            }
        }
        if (selection) {
            actor->flags &= ~ACTOR_SUSPENDED;
            if (actor->health > 0)
                SetActorWeapon(actor, WEAPON_ADD_CONTACTS);
            SetActorCollision(actor, 1);
            PlayMotion(&actor->motion, 0);
        }
    }
}
