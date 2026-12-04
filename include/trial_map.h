#ifndef TENCHU2_TRIAL_MAP_H
#define TENCHU2_TRIAL_MAP_H

#include "map_object.h"
#include "terrain.h"
#include "file.h"

enum {
    TRIAL_MAP_COLUMNS = 32,
    TRIAL_MAP_ROWS = 32,
    TRIAL_TERRAIN_CHUNK_SIZE = 8,
    TRIAL_TERRAIN_CHUNK_COLUMNS = TRIAL_MAP_COLUMNS / TRIAL_TERRAIN_CHUNK_SIZE,
    TRIAL_TERRAIN_CHUNK_ROWS = TRIAL_MAP_ROWS / TRIAL_TERRAIN_CHUNK_SIZE,
    TRIAL_TERRAIN_CHUNK_COUNT = TRIAL_TERRAIN_CHUNK_COLUMNS * TRIAL_TERRAIN_CHUNK_ROWS,
    TRIAL_TERRAIN_LIGHT_COLUMNS = TRIAL_MAP_COLUMNS + 1,
    TRIAL_TERRAIN_LIGHT_ROWS = TRIAL_MAP_ROWS + 1,
    TRIAL_TERRAIN_LIGHT_CHANNELS = 11,
    TRIAL_TERRAIN_FACE_CAPACITY = 44
};

/* One height level is 1000 world-coordinate units. Callers retain both exact
 * action comparisons and partial bit tests; other terrain actions are separate. */
enum TrialTerrainSlope {
    TRIAL_TERRAIN_SLOPE_ONE_LEVEL = 2,
    TRIAL_TERRAIN_SLOPE_TWO_LEVELS = 4
};

/* Source terrain models store face metadata above the GPU texture-page bits.
 * Cardinal sides are local to the tile and rotate with terrain_rotation. */
enum TrialTerrainFaceKind {
    TRIAL_TERRAIN_FACE_NORTH = 0,
    TRIAL_TERRAIN_FACE_EAST = 1,
    TRIAL_TERRAIN_FACE_SOUTH = 2,
    TRIAL_TERRAIN_FACE_WEST = 3,
    TRIAL_TERRAIN_FACE_TOP = 4,
    TRIAL_TERRAIN_FACE_UNDERSIDE = 5
};

enum {
    TRIAL_TERRAIN_FACE_KIND_SHIFT = 9,
    TRIAL_TERRAIN_FACE_LEVEL_SHIFT = 12,
    TRIAL_TERRAIN_FACE_BANK_SHIFT = 15,
    TRIAL_TERRAIN_FACE_LOWER_BANK = 0x8000
};

/* The trial/editor grid is distinct from the campaign's file-layout rows. */
typedef struct TrialMapCell {
    unsigned char terrain, terrain_rotation, object, object_rotation;
    unsigned short heights; /* The high byte is the placed object's height. */
    short action;
    unsigned char terrain_variant, unknown9;
    unsigned char terrain_group, placement; /* Group index, not a source-model ID. */
} TrialMapCell;

/* High-nibble tags in TrialMapCell.action identify a switch or its remote
 * trap emitter. They are separate from TrialObjectDefinition.flags. */
enum TrialTerrainTrapKind {
    TRIAL_TERRAIN_TRAP_MASK = 0xf000,
    TRIAL_TERRAIN_ARROW_TRAP = 0x4000,
    TRIAL_TERRAIN_TRAP_SWITCH = 0x5000,
    TRIAL_TERRAIN_SPEAR_TRAP = 0x6000,
    TRIAL_TERRAIN_SMOKE_TRAP = 0x8000
};

/* Two on-disc bytes expand into the twelve-byte working cell above. */
typedef struct TrialPackedCell {
    unsigned char terrain, object; /* Six-bit index, then two-bit rotation. */
} TrialPackedCell;

typedef struct TrialTerrainGroup {
    short kind, count; /* Editor placement category and variant count. */
    short tiles[8]; /* Terrain variants; kind 64 uses tiles[0] as an object index. */
} TrialTerrainGroup;

typedef struct TrialTerrainDefinition {
    short action;
    unsigned short heights;
} TrialTerrainDefinition;

typedef struct TrialTerrainLightSamples {
    unsigned char shade[TRIAL_TERRAIN_LIGHT_CHANNELS];
    unsigned char unknownb; /* Cleared with the cache; no channel consumer known. */
} TrialTerrainLightSamples;

typedef struct TrialTerrainBounds {
    int min_x, max_x, min_z, max_z;
} TrialTerrainBounds;

typedef struct TrialTerrainCorners {
    short value[4];
} TrialTerrainCorners;

typedef struct TrialMapPlacement {
    unsigned char kind, column, row; /* Kind 255 marks an unused placement. */
    unsigned char route_count;
    unsigned char route[160]; /* Packed movement or facing/wait commands. */
} TrialMapPlacement;

/* Low-nibble object shapes cover these portions of a 4-by-4 cell grid. */
enum TrialObjectFootprintKind {
    TRIAL_FOOTPRINT_CENTER = 1,
    TRIAL_FOOTPRINT_STRIP = 2,
    TRIAL_FOOTPRINT_HALF = 4
};

typedef struct TrialObjectDefinition {
    short flags;
    union {
        unsigned short packed; /* Editor brush copies both bytes together. */
        struct {
            unsigned char height, unknown3;
        } bytes;
    } heights;
} TrialObjectDefinition;

typedef struct TrialTrapTarget {
    short flags; /* Low bit records an already selected target. */
    unsigned short cell; /* Row in the high byte, column in the low byte. */
} TrialTrapTarget;

enum {
    TRIAL_COLLISION_COLUMNS = 4,
    TRIAL_COLLISION_ROWS = 4,
    TRIAL_COLLISION_CELLS = TRIAL_COLLISION_COLUMNS * TRIAL_COLLISION_ROWS
};

/* TerrainMap includes the first cell of its variable-length tail. The fixed
 * trial map reserves sixteen cells in total for the common terrain queries. */
typedef struct TrialCollisionMapStorage {
    TerrainMap terrain;
    TerrainCell extra_cells[TRIAL_COLLISION_CELLS - 1];
} TrialCollisionMapStorage;

extern TrialMapCell TrialMapLayout[TRIAL_MAP_ROWS][TRIAL_MAP_COLUMNS];
extern TrialObjectDefinition TrialObjectDefinitions[];
/* Rotation-indexed X/Z offsets: collision units and world units, respectively. */
extern short TrialTrapProbeOffsets[4][2], TrialTrapActionOffsets[4][2];
extern unsigned short TrialFootprintNeighborTests[], TrialFootprintNeighborMasks[];
extern short TrialRectangularFootprints[];
extern ModelInstance *TrialTerrainChunks[TRIAL_TERRAIN_CHUNK_COUNT];
extern ModelInstance *TrialTerrainSourceModels[];
extern TrialTerrainGroup TrialTerrainGroups[];
extern TrialTerrainDefinition TrialTerrainDefinitions[];
extern TrialPackedCell TrialPackedMap[TRIAL_MAP_ROWS * TRIAL_MAP_COLUMNS];
extern TrialMapPlacement TrialMapPlacements[20];
extern ModelHeader TrialTerrainHeaderTemplate;
extern const TrialTerrainBounds TrialTerrainChunkBounds;
extern short TrialTerrainScreenLimits[6][2];
extern short TrialTerrainGroupCount, TrialTerrainModelCount, TrialTerrainChunkCount;
extern short TrialLayoutObjectCount, TrialPlacementCount;
extern PointerBundle *TrialTerrainModelArchive, *TrialObjectModelArchive;
/* A 33-by-33 corner grid: eleven height channels and one retained byte. */
extern TrialTerrainLightSamples *TrialTerrainLighting;
/* Cells retain pointers into this allocated node array until FreeTrialMap. */
extern TerrainNode *TrialCollisionNodes;
extern TrialCollisionMapStorage TrialCollisionMap;
extern short TrialTerrainLightHeights[TRIAL_TERRAIN_LIGHT_CHANNELS], TrialTerrainLightMaskOffsets[16];
extern unsigned char TrialTerrainLightBase[TRIAL_TERRAIN_LIGHT_CHANNELS];
extern short TrialTerrainSlopeShadeCorners[2][4][3];
extern short TrialTerrainShadeCorners[2][6][4]; /* Bank, face kind, corner. */
extern short TrialTerrainShadeLevels[2][8];
extern char TrialMapResourcePath[];
extern const char TrialMapPackFormat[], TrialMapPackDirectory[];
extern const char TrialMapListFormat[], TrialMapStageDirectory[];
extern const char TrialTerrainDefinitionFormat[], TrialObjectDefinitionFormat[];
extern const char TrialTerrainTextureFormat[], TrialObjectTextureFormat[];
extern const char TrialTerrainModelFormat[], TrialObjectModelFormat[];

void LoadTrialMapTheme(short theme, short keep_layout);
void FreeTrialMap(void);
void FreeTrialMapTheme(void);
void FreeTrialTerrainModels(void);
void FindTrialTerrainVariant(short terrain, unsigned char *group_index,
                             unsigned char *variant);
void DecodeTrialMap(const TrialPackedCell *packed);
void GetTrialTerrainLightHeights(TrialMapCell *cell, short heights[2]);
void UpdateTrialTerrainLighting(short column, short row, short variation);
void ShadeTrialTerrainFace(TrialMapCell *cell, ModelFace *face,
                          TrialTerrainLightSamples *samples);
void PrepareTrialTerrainFaces(ModelFace *faces, short column, short row,
                             short count, short mode);
ModelInstance *BuildTrialTerrainChunk(short column, short row);
void BuildTrialTerrainModels(void);
void DrawTrialTerrain(void);
void UpdateTrialTerrainVisibility(void);
short IsTrialTerrainOnScreen(short x, short y, short z);
extern short TrialTerrainMergeFaces;

short FindTrialTrapTarget(int row, int column, TrialTrapTarget *targets,
                         int count, int switches);
void TagTrialActionSurface(TerrainNode *nodes, int count, int row, int column,
                           int height, int action);
int IsTrialTrapCovered(TerrainNode *nodes, int count, int row, int column);
void ApplyTrialObjectFootprint(TerrainNode *nodes, int count, int row, int column,
                               short model);
short GetTrialObjectFootprint(int row, int column, short height);
void ExtendTrialObjectFootprint(TerrainNode *ground, TerrainNode *raised);
void ShadeTrialTerrainModel(int row, int column, int x, int y, int z,
                           int rotation);
void ShadeTrialObjectTerrain(int row, int column, int height, short rotation);
void FinalizeTrialObjectSurfaces(TerrainNode *nodes, int count);
void InitTrialMapObjects(TerrainNode *nodes, int count);
int CountTrialTerrainNodes(void);
int BuildTrialTerrainNodes(TerrainNode *nodes, short column, short row);
void BuildTrialCollisionMap(void);
void PublishTrialCollisionMap(TerrainNode *nodes, int count);
void InitTrialTerrainCell(TerrainNode *nodes, TerrainCell *cell, int count);

#endif
