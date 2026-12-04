#include "audio.h"

int XaReadResetWord = 0;
CdlLOC XaReadPosition = {0};
int XaStartSector = 0;
int XaEndSector = 0;
XaTrack *XaPlayingTrack = 0;
int XaPlaybackOffset = 0;
/* Startup contains zero; a null track keeps the update inactive. */
short XaPlaybackState = XA_START;
