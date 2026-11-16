#include "audio.h"

void SetMasterVolume(short volume)
{
    if (volume < 0)
        volume = 127;
    SsSetMVol(volume, volume);
}
