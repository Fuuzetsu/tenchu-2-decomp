#ifndef TENCHU2_MAP_MODEL_H
#define TENCHU2_MAP_MODEL_H

#include "model.h"
#include "map_object.h"
#include "mission_state.h"

#define MAP_MEMORY_BASE ((unsigned char *)0x800dd000)
#define MAP_MEMORY_SIZE 0x64000
#define MAP_MODEL_SLOTS 128
#define MAP_MODEL_PAGES 1360
#define MAP_MODEL_PAGE_SHIFT 8
#define MAP_MODEL_PAGE_SIZE (1 << MAP_MODEL_PAGE_SHIFT)

/* Layout origins use one unit per 1,000 world units. Ordinary cells are
 * sixteen units on every axis; Gohda Castle alone uses six-unit Y layers.
 * Callers retain their original signed/unsigned shifts and short narrowing. */
enum {
    MAP_COORDINATE_SCALE = 1000,
    MAP_CELL_SHIFT = 4,
    MAP_CELL_UNITS = 1 << MAP_CELL_SHIFT,
    MAP_CELL_HALF_UNITS = MAP_CELL_UNITS / 2,
    MAP_CASTLE_CELL_HEIGHT_UNITS = 6,
    MAP_CELL_WORLD_SIZE = MAP_CELL_UNITS * MAP_COORDINATE_SCALE,
    MAP_CELL_WORLD_HALF_SIZE = MAP_CELL_WORLD_SIZE / 2,
    MAP_CASTLE_CELL_WORLD_HEIGHT = MAP_CASTLE_CELL_HEIGHT_UNITS * MAP_COORDINATE_SCALE
};

typedef struct MapModelSlot {
    ModelInstance model;
    short first_page, page_count;
} MapModelSlot;

/* Fixed partitions inside the map arena. Its final 0x400 bytes are cleared by
 * storage initialization but lie beyond the scratch buffer cleared on reload. */
#define MAP_MODEL_SLOT_BYTES (MAP_MODEL_SLOTS * sizeof(MapModelSlot))
#define MAP_MODEL_DATA_BYTES (MAP_MODEL_PAGES * MAP_MODEL_PAGE_SIZE)
#define MAP_CELL_SLOT_BYTES 0x2000
#define MAP_MODEL_SCRATCH_BYTES 0x7000
#define MAP_MODEL_DATA_OFFSET MAP_MODEL_SLOT_BYTES
#define MAP_CELL_SLOT_OFFSET (MAP_MODEL_DATA_OFFSET + MAP_MODEL_DATA_BYTES)
#define MAP_MODEL_SCRATCH_OFFSET (MAP_CELL_SLOT_OFFSET + MAP_CELL_SLOT_BYTES)

/* Resident entries contain a slot index with no high bits. Both allocation
 * failures retain NOT_RESIDENT, so the streamer retries them. ABSENT_BIT
 * distinguishes cells without a model file from those awaiting a load. */
enum MapCellState {
    MAP_CELL_SLOT_MASK = 0x0fff,
    MAP_CELL_NOT_RESIDENT = 0x4000,
    MAP_CELL_NO_MODEL_SLOT = 0x5000,
    MAP_CELL_PAGE_SEARCH_FAILED = 0x6000,
    MAP_CELL_ABSENT_BIT = 0x8000,
    MAP_CELL_ABSENT = 0xc000,
    MAP_CELL_STATUS_MASK = 0xf000
};

enum MapStreamAudioMode {
    MAP_STREAM_AUDIO_FADE = -1,
    MAP_STREAM_AUDIO_IDLE = 0,
    MAP_STREAM_AUDIO_WAIT = 1
};

enum {
    MAP_STREAM_NO_CELL = -1,
    MAP_MODEL_NO_PAGE = -1,
    MAP_PAGE_NO_OWNER = -1
};

/* The renderer selects row one below the signed camera-pitch threshold. */
enum MapBackgroundShade {
    MAP_BACKGROUND_HIGH_PITCH,
    MAP_BACKGROUND_LOW_PITCH,
    MAP_BACKGROUND_SHADE_COUNT
};

enum {
    MAP_BACKGROUND_PITCH_SPLIT = 224,
    MAP_FLICKER_BASE_COLOR = 200,
    MAP_FLICKER_FULL_COLOR = 255,
    MAP_FLICKER_FIRST_COLOR = 248
};

typedef struct MapRenderSettings {
    int draw_distance;
    unsigned int flags;
    short background_colors[MAP_BACKGROUND_SHADE_COUNT][3];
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
    short origin_x, origin_y, origin_z; /* In MAP_COORDINATE_SCALE world units. */
    short cells_x, cells_y, cells_z;
} MapLayoutHeader;

/* The loader tests only the low halfword of each four-byte map.msd record.
 * The upper halfword is unread, including when deciding whether a cell exists. */
typedef struct MapLayoutCell {
    short present, unused;
} MapLayoutCell;

enum { MAP_LAYOUT_HEADER_RECORDS = sizeof(MapLayoutHeader) / sizeof(MapLayoutCell) };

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

enum StoryMapOverrideTarget {
    MAP_OVERRIDE_SCRIPT_BOUNDS = 1,
    MAP_OVERRIDE_SECOND_REGION = 2
};

extern StoryMapOverride StoryMapOverrides[9];

typedef struct MapViewWindow {
    int min_x, min_z, max_x, max_z;
} MapViewWindow;

extern MapViewWindow MapViewWindows[8];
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
