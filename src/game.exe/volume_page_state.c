#include "file.h"

/* Current cached index page and its absolute disc sector. */
VolumeFile *VolumePage = 0;
int VolumeSector = 0;
