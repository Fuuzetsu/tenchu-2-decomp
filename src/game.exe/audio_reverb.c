#include "audio.h"

void SetSoundReverb(short volume)
{
    if (SoundBankData == 0)
        volume = 0;
    if (volume == 0)
        SsUtReverbOff();
    else
        SsUtReverbOn();
    SsSetRVol(volume, volume);
}
