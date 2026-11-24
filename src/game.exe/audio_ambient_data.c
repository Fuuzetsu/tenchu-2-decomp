#include "audio.h"

/* Map-indexed ticks: zero disables ambience; negative values use random timing. */
short AmbientSoundIntervals[24] = {
    142, 149, 142, -1, 30, 45, 45, 0,
    45, -1, 235, -1, 141, 207, 160, 86,
    -1, 65, -1, 149, 0, 86, 56, 86,
};
