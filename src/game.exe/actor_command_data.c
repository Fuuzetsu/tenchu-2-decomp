#include "actor_ai.h"

/* Each sequence is newest first. Zero ends the buttons, -1 ends the table. */
PadCommand ActorCommandTables[3][5] = {
    { /* Standing: double-tap movement. */
        {0x111, {PAD_UP, PAD_UP}},
        {0x112, {PAD_DOWN, PAD_DOWN}},
        {0x113, {PAD_RIGHT, PAD_RIGHT}},
        {0x114, {PAD_LEFT, PAD_LEFT}},
        {-1, {0}}
    },
    { /* Crouching: direction, release direction, direction while holding crouch. */
        {0x210, {PAD_CROUCH | PAD_UP, PAD_CROUCH, PAD_CROUCH | PAD_UP}},
        {0x211, {PAD_CROUCH | PAD_DOWN, PAD_CROUCH, PAD_CROUCH | PAD_DOWN}},
        {0x212, {PAD_CROUCH | PAD_RIGHT, PAD_CROUCH, PAD_CROUCH | PAD_RIGHT}},
        {0x213, {PAD_CROUCH | PAD_LEFT, PAD_CROUCH, PAD_CROUCH | PAD_LEFT}},
        {-1, {0}}
    },
    { /* Jump/ready specials; the final two records are unused zero rows. */
        {ACTOR_ACTION_JUMP_TURN, {PAD_JUMP | PAD_UP, PAD_UP, PAD_DOWN}},
        {ACTOR_ACTION_ATTACK_FORWARD, {PAD_ATTACK | PAD_UP, PAD_UP}},
        {-1, {0}},
        {0, {0}},
        {0, {0}}
    }
};
