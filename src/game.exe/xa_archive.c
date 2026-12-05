#include "audio.h"

void LoadXaArchive(char *path, XaTrack *tracks)
{
    CdlFILE file;
    unsigned char parameters[8];

    parameters[0] = CdlModeSpeed;
    XaPlayingTrack = 0;
    XaPlaybackState = XA_STOPPED;
    if (path == 0) {
        SetXaVolume(0);
        SsSetSerialAttr(SS_SERIAL_A, SS_MIX, SS_SON);
    } else {
        while (!CdControlB(CdlSetmode, parameters, 0)) {}
        while (CdSearchFile(&file, path) == (CdlFILE *)-1) {}
        CdControl(CdlPause, 0, 0);
        XaTrackTable = tracks;
        XaArchivePosition = file.pos;
    }
}
