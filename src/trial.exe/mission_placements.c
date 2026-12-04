#include "trial_mission.h"
#include "trial_editor.h"
#include "item.h"

void SetupTrialMissionActors(void)
{
    VECTOR position;
    TrialMapPlacement *placement = TrialEditorMissionData.placements;
    TrialMapCell *cell;
    TrialMapCell (*map)[32];
    Actor *actor;
    short objective;
    int i, height, cell_offset;
    short group, thinking;

    TrialRemainingEnemies = 0;
    PlayerActor->position->vx = placement->column * 2000 - 31000;
    PlayerActor->position->vz = 31000 - placement->row * 2000;
    PlayerActor->position->vy =
        -((TrialMapLayout[placement->row][placement->column].heights >> 8) * 1000);
    PlayerActor->position->pad = ((placement->route[0] & 12) << 8) + 2048;
    PlayerActor->rotation->vy = PlayerActor->position->pad;
    PlayerActor->home = *PlayerActor->position;
    objective = TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK;
    ReadPadPorts();
    for (i = 1; i < 20; i++) {
        placement = &TrialEditorMissionData.placements[i];
        if (placement->kind == 255)
            continue;
        map = TrialMapLayout;
        /* Form both grid offsets before adding the expanded-map base. */
        cell_offset = placement->column * sizeof(*cell) +
                      placement->row * sizeof(*map);
        cell = (TrialMapCell *)((unsigned char *)map + cell_offset);
        if (cell->action & 0x400)
            height = (unsigned char)cell->heights;
        else
            height = -(cell->heights >> 8);
        height *= 1000;
        if ((unsigned char)(placement->kind + 0x70) < 4) {
            position.vx = placement->column * 2000 - 31000;
            position.vz = 31000 - placement->row * 2000;
            position.vy = height;
            /* Retail retains the fourth vector word from the caller's stack. */
            PlaceItemPickup(&position, TrialPlacementItems[placement->kind & 15]);
            continue;
        }
        actor = CreateActor(placement->kind, &TrialActorSpawnOrigin);
        actor->position->vx = placement->column * 2000 - 31000;
        actor->position->vz = 31000 - placement->row * 2000;
        actor->position->vy = height;
        actor->position->pad = ((placement->route[0] & 12) << 8) + 2048;
        actor->rotation->vy = actor->position->pad;
        actor->home = *actor->position;
        if (actor->kind == ACTOR_KIND_KIKU)
            actor->health = actor->max_health = 50;
        group = 0;
        if ((actor->kind & 0xf0) == 0x10) {
            actor->target = 0;
            group = 1;
        } else if (objective == TRIAL_OBJECTIVE_REACH && actor->kind == 0xed) {
            group = 1;
            actor->target = 0;
            actor->health = -1;
        } else if ((actor->kind & 0xf0) == 0x60) {
            actor->target = PlayerActor;
            group = 2;
        } else if ((unsigned int)((unsigned short)objective - TRIAL_OBJECTIVE_ESCORT) < 2)
            actor->target = Actors[1];
        else
            actor->target = PlayerActor;
        switch (group) {
        case 1:
            UpdateMotion(&actor->motion, 0);
            break;
        default:
            if (UpdateMotion(&actor->motion, ACTOR_ACTION_DRAW_WEAPON) < 0) {
                UpdateMotion(&actor->motion, 0x100);
                actor->state = ACTOR_STATE_READY;
                actor->flags |= ACTOR_AWARENESS_COMBAT;
                SetActorWeapon(actor, WEAPON_DRAW);
            } else
                UpdateMotion(&actor->motion, 0);
            break;
        }
        if (placement->route_count >= 2 || actor->kind == ACTOR_KIND_KIKU) {
            if (group == 2)
                thinking = 0x1518;
            else
                thinking = i & 1 ? 0x2118 : 0x2128;
        } else if (group == 1)
            thinking = 0;
        else if (group == 2)
            thinking = 0x1513;
        else if (height > 0)
            thinking = i & 1 ? 0x2114 : 0x2124;
        else
            thinking = i & 1 ? 0x2113 : 0x2123;
        actor->flags |= SetupActorThinking(&actor->thinking, thinking);
        if (objective == TRIAL_OBJECTIVE_PROTECT) {
            if (actor->kind == ACTOR_KIND_MATSUNOSHIN) {
                actor->health = actor->max_health = 50;
                actor->thinking.functions[0] = IgnoreActorInput;
                actor->flags &= ~ACTOR_AI_ENABLED;
                actor->thinking.functions[ACTOR_AWARENESS_SUSPICIOUS] = 0;
            }
        } else if (actor->kind == ACTOR_KIND_KIKU) {
            actor->flags &= ~ACTOR_AI_ENABLED;
            actor->thinking.functions[ACTOR_AWARENESS_SUSPICIOUS] = 0;
        }
        actor->thinking.patrol.wait = 0;
        actor->thinking.patrol.index = 0;
        if (placement->route_count < 2)
            actor->thinking.patrol.points = 0;
        else
            CreateTrialActorPatrol(actor, i);
        actor->thinking.id = i;
        SetupActorInventory(actor);
        if (group == 0)
            TrialRemainingEnemies++;
    }
}
