#include "actor_ai.h"

/* Each sequence is newest first. Zero ends the buttons, -1 ends the table. */
PadCommand ActorCommandTables[3][5] = {
    { /* Standing: double-tap movement. */
        {ACTOR_ACTION_READY_DODGE_FORWARD, {PAD_UP, PAD_UP}},
        {ACTOR_ACTION_READY_DODGE_BACKWARD, {PAD_DOWN, PAD_DOWN}},
        {ACTOR_ACTION_READY_DODGE_RIGHT, {PAD_RIGHT, PAD_RIGHT}},
        {ACTOR_ACTION_READY_DODGE_LEFT, {PAD_LEFT, PAD_LEFT}},
        {PAD_COMMAND_NONE, {PAD_COMMAND_INPUT_END}}
    },
    { /* Crouching: direction, release direction, direction while holding crouch. */
        {ACTOR_ACTION_CROUCH_DODGE_FORWARD,
         {PAD_CROUCH | PAD_UP, PAD_CROUCH, PAD_CROUCH | PAD_UP}},
        {ACTOR_ACTION_CROUCH_DODGE_BACKWARD,
         {PAD_CROUCH | PAD_DOWN, PAD_CROUCH, PAD_CROUCH | PAD_DOWN}},
        {ACTOR_ACTION_CROUCH_DODGE_RIGHT,
         {PAD_CROUCH | PAD_RIGHT, PAD_CROUCH, PAD_CROUCH | PAD_RIGHT}},
        {ACTOR_ACTION_CROUCH_DODGE_LEFT,
         {PAD_CROUCH | PAD_LEFT, PAD_CROUCH, PAD_CROUCH | PAD_LEFT}},
        {PAD_COMMAND_NONE, {PAD_COMMAND_INPUT_END}}
    },
    { /* Jump/ready specials; the final two records are unused zero rows. */
        {ACTOR_ACTION_JUMP_TURN, {PAD_JUMP | PAD_UP, PAD_UP, PAD_DOWN}},
        {ACTOR_ACTION_ATTACK_FORWARD, {PAD_ATTACK | PAD_UP, PAD_UP}},
        {PAD_COMMAND_NONE, {PAD_COMMAND_INPUT_END}},
        {0, {0}},
        {0, {0}}
    }
};
