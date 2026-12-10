#include "trial_mission.h"
#include "trial_editor.h"
#include "trial_patrol.h"
#include "item.h"

/* Setup policy, separate from the actor kind's high-nibble category. */
enum TrialActorSetupRole {
    TRIAL_ACTOR_COMBATANT,
    TRIAL_ACTOR_UNTARGETED,
    TRIAL_ACTOR_FLEEING
};

void SetupTrialMissionActors(void)
{
    VECTOR position;
    TrialMapPlacement *placement = TrialEditorMissionData.placements;
    TrialMapCell *cell;
    TrialMapCell (*map)[TRIAL_MAP_COLUMNS];
    Actor *actor;
    short objective;
    int i, height, cell_offset;
    short role, thinking;

    TrialRemainingEnemies = 0;
    PlayerActor->position->vx =
        placement->column * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X;
    PlayerActor->position->vz =
        TRIAL_MAP_CENTER_OFFSET_Z - placement->row * TRIAL_MAP_CELL_SIZE;
    PlayerActor->position->vy =
        -((TrialMapLayout[placement->row][placement->column].heights >> 8) *
          TRIAL_TERRAIN_LEVEL_HEIGHT);
    PlayerActor->position->pad = ((placement->route[0] & TRIAL_PATROL_FACING_MASK) << 8) + 2048;
    PlayerActor->rotation->vy = PlayerActor->position->pad;
    PlayerActor->home = *PlayerActor->position;
    objective = TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK;
    ReadPadPorts();
    for (i = 1; i < TRIAL_MAP_PLACEMENT_COUNT; i++) {
        placement = &TrialEditorMissionData.placements[i];
        if (placement->kind == TRIAL_PLACEMENT_UNUSED)
            continue;
        map = TrialMapLayout;
        /* Form both grid offsets before adding the expanded-map base. */
        cell_offset = placement->column * sizeof(*cell) +
                      placement->row * sizeof(*map);
        cell = (TrialMapCell *)((unsigned char *)map + cell_offset);
        if (cell->action & TRIAL_TERRAIN_UNDERGROUND)
            height = (unsigned char)cell->heights;
        else
            height = -(cell->heights >> 8);
        height *= TRIAL_TERRAIN_LEVEL_HEIGHT;
        if ((unsigned char)(placement->kind + 0x70) < 4) {
            position.vx = placement->column * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X;
            position.vz = TRIAL_MAP_CENTER_OFFSET_Z - placement->row * TRIAL_MAP_CELL_SIZE;
            position.vy = height;
            /* Retail retains the fourth vector word from the caller's stack. */
            PlaceItemPickup(&position, TrialPlacementItems[placement->kind & 15]);
            continue;
        }
        actor = CreateActor(placement->kind, &TrialActorSpawnOrigin);
        actor->position->vx = placement->column * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X;
        actor->position->vz = TRIAL_MAP_CENTER_OFFSET_Z - placement->row * TRIAL_MAP_CELL_SIZE;
        actor->position->vy = height;
        actor->position->pad = ((placement->route[0] & TRIAL_PATROL_FACING_MASK) << 8) + 2048;
        actor->rotation->vy = actor->position->pad;
        actor->home = *actor->position;
        if (actor->kind == ACTOR_KIND_KIKU)
            actor->health = actor->max_health = 50;
        role = TRIAL_ACTOR_COMBATANT;
        if ((actor->kind & ACTOR_KIND_GROUP_MASK) == 0x10) {
            actor->target = 0;
            role = TRIAL_ACTOR_UNTARGETED;
        } else if (objective == TRIAL_OBJECTIVE_REACH && actor->kind == TRIAL_PLACEMENT_SHIUNSAI) {
            role = TRIAL_ACTOR_UNTARGETED;
            actor->target = 0;
            actor->health = -1;
        } else if ((actor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_CIVILIAN) {
            actor->target = PlayerActor;
            role = TRIAL_ACTOR_FLEEING;
        } else if ((unsigned int)((unsigned short)objective - TRIAL_OBJECTIVE_ESCORT) < 2)
            actor->target = Actors[1];
        else
            actor->target = PlayerActor;
        switch (role) {
        case TRIAL_ACTOR_UNTARGETED:
            UpdateMotion(&actor->motion, ACTOR_ACTION_NORMAL_IDLE);
            break;
        default:
            if (UpdateMotion(&actor->motion, ACTOR_ACTION_DRAW_WEAPON) < 0) {
                UpdateMotion(&actor->motion, ACTOR_ACTION_READY_IDLE);
                actor->state = ACTOR_STATE_READY;
                actor->flags |= ACTOR_AWARENESS_COMBAT;
                SetActorWeapon(actor, WEAPON_DRAW);
            } else
                UpdateMotion(&actor->motion, ACTOR_ACTION_NORMAL_IDLE);
            break;
        }
        if (placement->route_count >= 2 || actor->kind == ACTOR_KIND_KIKU) {
            if (role == TRIAL_ACTOR_FLEEING)
                thinking = ACTOR_THINK_WAIT | ACTOR_THINK_FLEE |
                           ACTOR_THINK_WATCH | ACTOR_THINK_PATROL;
            else
                thinking = i & 1 ? ACTOR_THINK_PURSUE | ACTOR_THINK_COMBAT |
                                   ACTOR_THINK_WATCH | ACTOR_THINK_PATROL
                                 : ACTOR_THINK_PURSUE | ACTOR_THINK_COMBAT |
                                   ACTOR_THINK_INVESTIGATE | ACTOR_THINK_PATROL;
        } else if (role == TRIAL_ACTOR_UNTARGETED)
            thinking = ACTOR_THINK_IGNORE;
        else if (role == TRIAL_ACTOR_FLEEING)
            thinking = ACTOR_THINK_WAIT | ACTOR_THINK_FLEE |
                       ACTOR_THINK_WATCH | ACTOR_THINK_LOOK_AROUND;
        else if (height > 0)
            thinking = i & 1 ? ACTOR_THINK_PURSUE | ACTOR_THINK_COMBAT |
                               ACTOR_THINK_WATCH | ACTOR_THINK_WANDER
                             : ACTOR_THINK_PURSUE | ACTOR_THINK_COMBAT |
                               ACTOR_THINK_INVESTIGATE | ACTOR_THINK_WANDER;
        else
            thinking = i & 1 ? ACTOR_THINK_PURSUE | ACTOR_THINK_COMBAT |
                               ACTOR_THINK_WATCH | ACTOR_THINK_LOOK_AROUND
                             : ACTOR_THINK_PURSUE | ACTOR_THINK_COMBAT |
                               ACTOR_THINK_INVESTIGATE | ACTOR_THINK_LOOK_AROUND;
        actor->flags |= SetupActorThinking(&actor->thinking, thinking);
        if (objective == TRIAL_OBJECTIVE_PROTECT) {
            if (actor->kind == ACTOR_KIND_MATSUNOSHIN) {
                actor->health = actor->max_health = 50;
                actor->thinking.functions[ACTOR_AWARENESS_IDLE] = IgnoreActorInput;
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
        if (role == TRIAL_ACTOR_COMBATANT)
            TrialRemainingEnemies++;
    }
}
