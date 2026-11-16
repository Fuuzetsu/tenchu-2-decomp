#include "audio.h"

int PlayXaTrack(short track)
{
    CdlFILTER filter;
    CdlLOC position;
    unsigned char parameters[8];

    parameters[0] = CdlModeSpeed | CdlModeRT | CdlModeSF;
    StopXaTrack();
    for (XaPlayingTrack = XaTrackTable; XaPlayingTrack->end_bcd != 0; XaPlayingTrack++) {
        if (XaPlayingTrack->id == track)
            break;
    }
    if (XaPlayingTrack->end_bcd == 0) {
        XaPlayingTrack = 0;
        return 0;
    }
    XaPlaybackState = XA_START;
    XaStartSector = XaEndSector = CdPosToInt(&XaArchivePosition);
    position.sector = position.track = 0;
    position.minute = (unsigned short)XaPlayingTrack->start_bcd >> 8;
    position.second = XaPlayingTrack->start_bcd;
    XaStartSector += (CdPosToInt(&position) + 150) * 2;
    position.minute = (unsigned short)XaPlayingTrack->end_bcd >> 8;
    position.second = XaPlayingTrack->end_bcd;
    XaEndSector += (CdPosToInt(&position) + 150) * 2 - 1;
    filter.file = 1;
    filter.chan = XaPlayingTrack->channel;
    while (!CdControlB(CdlSetfilter, (unsigned char *)&filter, 0)) {}
    while (!CdControlB(CdlSetmode, parameters, 0)) {}
    XaPlaybackState = XA_START;
    VSyncCallback(UpdateXaPlayback);
    SetXaVolume(-1);
    SetMasterVolume(-1);
    return 1;
}
