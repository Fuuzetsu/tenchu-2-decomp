#include "audio.h"
#include "cd.h"
#include "save_state.h"

void StopXaTrack(void)
{
    SetXaVolume(0);
    XaPlaybackState = -1;
    VSyncCallback(0);
    if (XaPlayingTrack)
        while (!CdControl(CdlPause, 0, 0)) {}
    XaPlayingTrack = 0;
}

void ResumeXaTrack(void)
{
    if (XaPlayingTrack) {
        SetXaVolume(-1);
        XaPlaybackState = 1;
        VSyncCallback(UpdateXaPlayback);
    }
}

void SetXaVolume(short volume)
{
    if (volume < 0)
        volume = SaveState->music_volume;
    SsSetSerialVol(0, volume, volume);
}
