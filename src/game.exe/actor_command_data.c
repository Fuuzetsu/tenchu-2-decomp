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
    { /* Crouching: direction, release direction, direction while holding R1. */
        {0x210, {0x0810, 0x0800, 0x0810}},
        {0x211, {0x0840, 0x0800, 0x0840}},
        {0x212, {0x0820, 0x0800, 0x0820}},
        {0x213, {0x0880, 0x0800, 0x0880}},
        {-1, {0}}
    },
    { /* Jump/ready specials; the final two records are unused zero rows. */
        {0x607, {0x4010, PAD_UP, PAD_DOWN}},
        {0x910, {0x8010, PAD_UP}},
        {-1, {0}},
        {0, {0}},
        {0, {0}}
    }
};
