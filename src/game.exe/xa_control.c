#include "audio.h"
#include "cd.h"
#include "save_state.h"

void StopXaTrack(void)
{
    SetXaVolume(0);
    XaPlaybackState = XA_STOPPED;
    VSyncCallback(0);
    if (XaPlayingTrack)
        while (!CdControl(CdlPause, 0, 0)) {}
    XaPlayingTrack = 0;
}

void ResumeXaTrack(void)
{
    if (XaPlayingTrack) {
        SetXaVolume(-1);
        /* Resume seeks from the retained read position, not the track start. */
        XaPlaybackState = XA_SEEK;
        VSyncCallback(UpdateXaPlayback);
    }
}

void SetXaVolume(short volume)
{
    if (volume < 0)
        volume = SaveState->music_volume;
    SsSetSerialVol(SS_SERIAL_A, volume, volume);
}
