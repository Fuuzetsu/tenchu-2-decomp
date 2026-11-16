#include "audio.h"
#include "save_state.h"

void SetSoundEffectVolume(short volume)
{
    if (volume < 0)
        volume = SaveState->effects_volume;
    else if (volume == 0)
        SsUtAllKeyOff(0);
    SoundEffectLevel = volume;
}
