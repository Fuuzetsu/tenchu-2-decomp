#include "actor.h"
#include "audio.h"
#include "map_model.h"

void UpdateMapStreamingAudio(void)
{
    if (MissionStats->unknown00[0] == 3 || MissionStats->unknown00[0] == 4)
        return;
    if (MapStreamAudioState == 1) {
        if (XaPlaybackState == -1) {
            MapStreamAudioState = 0;
            MapStreamTrack = -1;
        }
    } else if (MapStreamAudioState) {
        MapStreamFadeLevel -= 4;
        if (MapStreamFadeLevel > 0) {
            SetXaVolume(MapStreamFadeLevel);
        } else {
            if (CurrentSequence == 30 || CurrentSequence == 216 ||
                CurrentSequence == 179 || CurrentSequence == 245)
                MapStreamAudioDelay++;
            StopXaTrack();
            MapStreamFadeLevel = 127;
            MapStreamAudioState = 0;
            MapStreamTrack = -1;
        }
    }
    if ((CurrentSequence == 30 || CurrentSequence == 216 ||
         CurrentSequence == 179 || CurrentSequence == 245) && MapStreamAudioDelay > 0) {
        MapStreamAudioDelay++;
        MapStreamingBusy = 1;
        if (!(MapStreamAudioDelay & 255))
            MapStreamAudioDelay = 0;
    }
}
