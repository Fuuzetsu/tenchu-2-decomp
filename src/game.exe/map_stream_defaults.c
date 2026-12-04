#include "map_model.h"

short ResidentMap = -1;
char MapSecondBackgroundSuffix[] = "2.mdl";
char MapLayoutFile[] = "map.msd";
char MapAlternateBackgroundSuffix[] = "2e.mdl";
short MapStreamFadeLevel = 127;
short MapStreamAudioDelay = 0;
short MapPreviousPendingCell = MAP_STREAM_NO_CELL;
short MapPendingCell = MAP_STREAM_NO_CELL;
