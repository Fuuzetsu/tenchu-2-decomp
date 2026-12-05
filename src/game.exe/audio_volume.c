#include "audio.h"

void SetMasterVolume(short volume)
{
    if (volume < 0)
        volume = SOUND_MAX_VOLUME;
    SsSetMVol(volume, volume);
}
