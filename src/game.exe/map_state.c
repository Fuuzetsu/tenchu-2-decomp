#include "map_model.h"

/* Shared loading, visibility and streaming state; reloads initialize only
 * the fields used by their original paths. */
int MapReadSize = 0;
short MapStreamX = 0;
short MapStreamY = 0;
short MapStreamZ = 0;
short MapCachedViewMinY = 0;
short MapViewMinX = 0;
short MapViewMaxX = 0;
short MapViewMinZ = 0;
short MapViewMaxZ = 0;
short MapViewMinY = 0;
short MapViewMaxY = 0;
MapModelSlot *MapModelSlots = 0;
ModelInstance *MapBackdrop = 0;
short MapPlaneSize = 0;
unsigned char *MapModelScratch = 0;
short *MapCellSlots = 0;
short MapPresentCells = 0;
short MapAllCellsLoaded = 0;
short MapCellCount = 0;
unsigned char *MapModelData = 0;
short MapScreenLimitY = 0;
short MapStreamTrack = 0;
short MapScreenLimitX = 0;
short MapStreamingBusy = 0;
short MapStreamAudioState = 0;
short MapCacheCenterX = 0;
short MapCacheCenterZ = 0;
short MapOriginX = 0;
short MapCellsX = 0;
short MapOriginZ = 0;
short MapCellsY = 0;
short MapOriginY = 0;
short MapCellsZ = 0;
short MapAlternateLayout = 0;
ModelInstance *MapBackground = 0;
ModelInstance *MapSecondBackground = 0;
