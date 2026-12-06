#include "audio.h"
#include "mission_state.h"

/* Map-indexed ticks: zero disables ambience; negative values use random timing. */
short AmbientSoundIntervals[GAME_MAP_COUNT] = {
    142, 149, 142, -1, 30, 45, 45, 0,
    45, -1, 235, -1, 141, 207, 160, 86,
    -1, 65, -1, 149, 0, 86, 56, 86,
};
