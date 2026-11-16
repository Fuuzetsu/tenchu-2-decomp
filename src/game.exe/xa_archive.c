#include "audio.h"

void LoadXaArchive(char *path, void *tracks)
{
    CdlFILE file;
    unsigned char parameters[8];

    parameters[0] = CdlModeSpeed;
    XaPlayingTrack = 0;
    XaPlaybackState = XA_STOPPED;
    if (path == 0) {
        SetXaVolume(0);
        SsSetSerialAttr(0, 0, 1);
    } else {
        while (!CdControlB(CdlSetmode, parameters, 0)) {}
        while (CdSearchFile(&file, path) == (CdlFILE *)-1) {}
        CdControl(CdlPause, 0, 0);
        XaTrackTable = tracks;
        XaArchivePosition = file.pos;
    }
}
