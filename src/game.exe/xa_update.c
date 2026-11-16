#include "audio.h"

void UpdateXaPlayback(void)
{
    unsigned char result[8];
    int status, sector;

    if (XaPlayingTrack == 0)
        return;
    switch (XaPlaybackState) {
    case XA_START:
        CdIntToPos(XaStartSector, &XaReadPosition);
        /* Fall through to the seek request. */
    case XA_SEEK:
        CdControl(CdlSetloc, (unsigned char *)&XaReadPosition, 0);
        CdControl(CdlSeekP, 0, 0);
        XaPlaybackState = XA_WAIT_SEEK;
        XaPlaybackOffset = 0;
        break;
    case XA_WAIT_SEEK:
        status = CdSync(1, result);
        switch (status) {
        case CdlDiskError:
            XaPlaybackState = XA_SEEK;
            break;
        case CdlComplete:
            XaPlaybackState = XA_WAIT_POSITION;
            CdControl(CdlReadS, 0, 0);
            XaReadResetWord = 0;
            break;
        }
        break;
    case XA_WAIT_POSITION:
    case XA_PLAYING:
        status = CdSync(1, result);
        switch (status) {
        case CdlDiskError:
            if (CdLastCom() != CdlGetlocP) {
                XaPlaybackState = XA_SEEK;
                return;
            }
            break;
        case CdlComplete:
            /* Retail copies four bytes, including the byte after the CD reply. */
            XaReadPosition = *(CdlLOC *)&result[5];
            if (CdLastCom() == CdlGetlocP) {
                sector = CdPosToInt(&XaReadPosition);
                if (sector >= XaEndSector) {
                    if (XaPlaybackState != XA_PLAYING || XaPlayingTrack->repeat)
                        XaPlaybackState = XA_START;
                    else
                        StopXaTrack();
                    return;
                }
                if (sector >= XaStartSector) {
                    XaPlaybackState = XA_PLAYING;
                    XaPlaybackOffset = sector - XaStartSector;
                }
            }
            break;
        default:
            return;
        }
        CdControlF(CdlGetlocP, 0);
        break;
    }
}
