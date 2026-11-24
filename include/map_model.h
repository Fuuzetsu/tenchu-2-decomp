#ifndef TENCHU2_MAP_MODEL_H
#define TENCHU2_MAP_MODEL_H

#include "model.h"
#include "map_object.h"

#define MAP_MEMORY_BASE ((unsigned char *)0x800dd000)
#define MAP_MEMORY_SIZE 0x64000
#define MAP_MODEL_SLOTS 128
#define MAP_MODEL_PAGES 1360
#define MAP_MODEL_PAGE_SIZE 256

typedef struct MapModelSlot {
    ModelInstance model;
    short first_page, page_count;
} MapModelSlot;

typedef struct MapRenderSettings {
    int draw_distance;
    unsigned int flags;
    short background_colors[2][3];
} MapRenderSettings;

enum MapRenderFlags {
    MAP_KEEP_CELLS = 1,
    MAP_SKY = 2,
    MAP_BACKDROP = 4,
    MAP_ROTATING_SKY = 8
};

typedef struct MapTextureAnimation {
    short target_palette_y;
    short palette_frames_y[3];
} MapTextureAnimation;

typedef struct MapLayoutHeader {
    short origin_x, origin_y, origin_z;
    short cells_x, cells_y, cells_z;
} MapLayoutHeader;

extern MapRenderSettings MapSettings[];
extern char MapResourcePath[64];
extern char MapDirectoryFormat[], MapStageDirectory[];
extern char MapTextureArchive[], MapBackgroundArchive[], MapAlternateBackgroundArchive[];
extern char MapFogFile[], MapBackdropFile[], MapBackgroundFile[], MapSecondBackgroundSuffix[];
extern char MapLayoutFile[], MapPackFormat[], MapPackDirectory[], MapCellFileFormat[];
extern char MapAlternateFogFile[], MapAlternateBackgroundFile[], MapAlternateBackgroundSuffix[];
extern char MapStoryPackFormat[];

typedef struct MapBounds {
    int min_x, min_y, min_z, max_x, max_y, max_z;
} MapBounds;

typedef struct StoryMapOverride {
    int min_x, min_z, max_x, max_z;
    short resource, target;
} StoryMapOverride;

extern StoryMapOverride StoryMapOverrides[9];

typedef struct MapViewWindow {
    int min_x, min_z, max_x, max_z;
} MapViewWindow;

extern MapViewWindow MapViewWindows[8];
extern MATRIX MapViewRotation;
extern short MapScreenLimitX, MapScreenLimitY;

extern ModelInstance *MapBackdrop, *MapBackground, *MapSecondBackground;
extern short MapPlaneSize, MapCellCount, MapPresentCells, MapAllCellsLoaded;
extern short MapCellsX, MapCellsY, MapCellsZ, MapCacheCenterX, MapCacheCenterZ;
extern short MapStreamingBusy, MapStreamAudioState, MapStreamTrack, MapAlternateLayout;
extern short MapStreamFadeLevel, MapStreamAudioDelay;
extern short MapPendingCell, MapPreviousPendingCell;
extern int MapReadSize;
extern short MapStreamX, MapStreamY, MapStreamZ, MapCachedViewMinY;
extern short MapViewMinX, MapViewMaxX, MapViewMinZ, MapViewMaxZ, MapViewMinY, MapViewMaxY;

extern MapModelSlot *MapModelSlots;
extern unsigned char *MapModelData, *MapModelScratch;
extern short *MapCellSlots;
extern short MapModelPageOwners[MAP_MODEL_PAGES];
extern short ResidentMap;
extern short MapOriginX, MapOriginY, MapOriginZ;
extern MapTextureAnimation MapTextureAnimations[];

void InitMapModel(ModelInstance *model, ModelHeader *header);
void RebaseMapModel(ModelInstance *model, ModelHeader *header, void *previous);
int ReleaseMapModel(short index);
void InitMapModelStorage(void);
void InitMapTextureAnimations(short map);
int CacheMapModel(int bytes, short x, short y, short z);
void LoadMapTextures(short map);
void LoadMissionMap(short map);
void LoadStoryMap(short map);
void MarkNearbyMapModels(VECTOR *position);
long GetMapVectorLength(long dx, long dy, long dz);
short IsMapCellOnScreen(short x, short y, short z);
void UpdateMapVisibility(void);
void UpdateMapStreaming(short reset);
void UpdateMapStreamingAudio(void);
void DrawMap(void);
void FreeMap(void);

#endif
