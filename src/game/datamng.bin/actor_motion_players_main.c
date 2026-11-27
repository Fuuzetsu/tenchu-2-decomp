#include "actor_motion_players.c"

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_players[3] = {
    {-1, -1, 0},
    {-1, -1, 0},
    {-1, -1, 0},
};
