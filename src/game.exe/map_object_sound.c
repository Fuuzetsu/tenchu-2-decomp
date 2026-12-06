#include "actor.h"
#include "map_object.h"

int rand(void);

void UpdateMapObjectSound(VECTOR *position, int kind, short *phase)
{
    int tick;
    if (kind == MAP_DECOR_RANDOM_SOUND && CurrentSequence == SEQUENCE_AYAME_TODA_CAMP_REACH_UNSEEN) {
        *phase = (*phase + 1) & 127;
        if (*phase == 0) {
            if (rand() & 1)
                *phase = 63;
            if (*phase == 0) {
                PlayActorSound(position, 0x2e);
                *phase = 1;
            }
        }
    } else if (kind == MAP_DECOR_PERIODIC_SOUND) {
        tick = VSync(-1);
        *phase += tick - PreviousMapObjectVSync;
        PreviousMapObjectVSync = tick;
        *phase &= 127;
        if (*phase > 23) {
            PlayActorSound(position, 0x2e);
            *phase = 0;
        }
    }
}
