#ifndef TENCHU2_TRIAL_MAP_H
#define TENCHU2_TRIAL_MAP_H

#include "map_object.h"
#include "terrain.h"
#include "file.h"

/* Japanese trial-menu theme order. Campaign map/resource IDs are separate. */
enum TrialMapTheme {
    TRIAL_MAP_DOJO = 0,
    TRIAL_MAP_VILLAGE = 1,
    TRIAL_MAP_CASTLE = 2,
    TRIAL_MAP_MOUNTAIN = 3,
    TRIAL_MAP_LAKE = 4,
    TRIAL_MAP_ISLAND = 5,
    TRIAL_MAP_TOWN = 6,
    TRIAL_MAP_BAMBOO_FOREST = 7,
    TRIAL_MAP_CAVE = 8,
    TRIAL_MAP_GIANT_SHIP = 9,
    TRIAL_MAP_WESTERN_CASTLE = 10,
    TRIAL_MAP_OFFICE = 11,
    TRIAL_MAP_COUNT = 12
};

/* Shared extent of the three resource-path workspaces, inferred from layout. */
enum { TRIAL_RESOURCE_PATH_BYTES = 64 };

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

/* Cell centers use X = column * size - offset_x and
 * Z = offset_z - row * size. These offsets locate centers, not map edges.
 * Raised surfaces use negative world Y; underground depths use positive Y. */
enum {
    TRIAL_MAP_CELL_SIZE = 2000,
    TRIAL_MAP_CELL_HALF_SIZE = TRIAL_MAP_CELL_SIZE / 2,
    TRIAL_MAP_CENTER_OFFSET_X = (TRIAL_MAP_COLUMNS - 1) * TRIAL_MAP_CELL_SIZE / 2,
    TRIAL_MAP_CENTER_OFFSET_Z = (TRIAL_MAP_ROWS - 1) * TRIAL_MAP_CELL_SIZE / 2,
    TRIAL_MAP_HALF_WIDTH = TRIAL_MAP_COLUMNS * TRIAL_MAP_CELL_SIZE / 2,
    TRIAL_MAP_HALF_DEPTH = TRIAL_MAP_ROWS * TRIAL_MAP_CELL_SIZE / 2,
    TRIAL_TERRAIN_LEVEL_HEIGHT = 1000
};

/* Chunk vertices are relative to a centered eight-by-eight tile grid. */
enum {
    TRIAL_TERRAIN_CHUNK_WORLD_SIZE = TRIAL_TERRAIN_CHUNK_SIZE * TRIAL_MAP_CELL_SIZE,
    TRIAL_TERRAIN_CHUNK_WORLD_HALF_SIZE = TRIAL_TERRAIN_CHUNK_WORLD_SIZE / 2,
    TRIAL_TERRAIN_CHUNK_CENTER_OFFSET =
        (TRIAL_TERRAIN_CHUNK_SIZE - 1) * TRIAL_MAP_CELL_SIZE / 2
};

enum {
    TRIAL_MAP_NO_OBJECT = 63,
    TRIAL_MAP_OBJECT_LIMIT = 63,
    TRIAL_MAP_NO_PLACEMENT = 255,
    TRIAL_MAP_PLACEMENT_COUNT = 20,
    TRIAL_MAP_ROUTE_CAPACITY = 160,
    TRIAL_MAP_ACTION_LIMIT = 125
};

/* Editor placement categories from the LST groups and their shipped labels.
 * These are distinct from the per-model action bits below. */
enum TrialTerrainGroupKind {
    TRIAL_TERRAIN_GROUP_GENERAL = 0,
    TRIAL_TERRAIN_GROUP_DEPRESSION = 1,
    TRIAL_TERRAIN_GROUP_OVER_WATER = 4,
    TRIAL_TERRAIN_GROUP_CAVE = 8,
    TRIAL_TERRAIN_GROUP_SLOPE = 16,
    TRIAL_TERRAIN_GROUP_PIT = 32,
    TRIAL_TERRAIN_GROUP_OBJECT = 64
};

/* A brush copies object flags into action when an object group is selected.
 * Preserve partial masks: trap tags can coexist with a terrain action. */
enum TrialTerrainAction {
    TRIAL_TERRAIN_SOLID = 1,
    TRIAL_TERRAIN_WATER = 8,
    TRIAL_TERRAIN_OVER_WATER = 0x10,
    TRIAL_TERRAIN_CAVE = 0x20,
    TRIAL_TERRAIN_PIT = 0x40,
    TRIAL_TERRAIN_WHIRLPOOL = 0x80,
    TRIAL_TERRAIN_UNDERGROUND = 0x400,
    TRIAL_TERRAIN_OBJECT_BRUSH = 0x800
};

/* One height level is TRIAL_TERRAIN_LEVEL_HEIGHT world units. Callers retain
 * exact action comparisons and partial bit tests; other actions are separate. */
enum TrialTerrainSlope {
    TRIAL_TERRAIN_SLOPE_ONE_LEVEL = 2,
    TRIAL_TERRAIN_SLOPE_TWO_LEVELS = 4,
    TRIAL_TERRAIN_SLOPES = TRIAL_TERRAIN_SLOPE_ONE_LEVEL | TRIAL_TERRAIN_SLOPE_TWO_LEVELS
};

/* Editor eligibility masks are only part of each rule: height, occupancy and
 * special object kinds are checked separately. Do not turn them into equality. */
enum {
    TRIAL_TERRAIN_PLACEMENT_SURFACES = TRIAL_TERRAIN_SOLID | TRIAL_TERRAIN_OVER_WATER |
        TRIAL_TERRAIN_CAVE | TRIAL_TERRAIN_UNDERGROUND,
    TRIAL_TERRAIN_OBJECT_EXCLUSIONS = TRIAL_TERRAIN_SLOPES | TRIAL_TERRAIN_WATER |
        TRIAL_TERRAIN_PIT | TRIAL_TERRAIN_WHIRLPOOL | TRIAL_TERRAIN_UNDERGROUND,
    TRIAL_TERRAIN_PATROL_EXCLUSIONS = TRIAL_TERRAIN_WATER | TRIAL_TERRAIN_PIT |
        TRIAL_TERRAIN_WHIRLPOOL | TRIAL_TERRAIN_UNDERGROUND
};

/* Gameplay uses the normal view. Editor cutaways remove selected upper faces
 * and may use wireframe; HIDE_RAISED also removes nonzero upper-bank levels.
 * The renderer treats every nonzero value as a cutaway, not just these two. */
enum TrialTerrainView {
    TRIAL_TERRAIN_VIEW_NORMAL = 0,
    TRIAL_TERRAIN_VIEW_CUTAWAY = 1,
    TRIAL_TERRAIN_VIEW_HIDE_RAISED = 2,
    TRIAL_TERRAIN_VIEW_COUNT = 3
};

/* Source terrain models store face metadata above the GPU texture-page bits.
 * Cardinal sides are local to the tile and rotate with terrain_rotation. */
enum TrialTerrainFaceKind {
    TRIAL_TERRAIN_FACE_NORTH = 0,
    TRIAL_TERRAIN_FACE_EAST = 1,
    TRIAL_TERRAIN_FACE_SOUTH = 2,
    TRIAL_TERRAIN_FACE_WEST = 3,
    TRIAL_TERRAIN_FACE_TOP = 4,
    TRIAL_TERRAIN_FACE_UNDERSIDE = 5,
    TRIAL_TERRAIN_FACE_KIND_COUNT = 6
};

enum TrialTerrainFaceBank {
    TRIAL_TERRAIN_UPPER_BANK = 0,
    TRIAL_TERRAIN_LOWER_BANK = 1,
    TRIAL_TERRAIN_FACE_BANK_COUNT = 2
};

enum {
    TRIAL_TERRAIN_FACE_KIND_SHIFT = 9,
    TRIAL_TERRAIN_FACE_KIND_MASK = 7, /* Encodings 6/7 remain unchecked. */
    TRIAL_TERRAIN_FACE_LEVEL_SHIFT = 12,
    TRIAL_TERRAIN_FACE_LEVEL_COUNT = 8,
    TRIAL_TERRAIN_FACE_LEVEL_MASK = 7,
    TRIAL_TERRAIN_FACE_BANK_SHIFT = 15,
    TRIAL_TERRAIN_FACE_BANK_MASK = 1,
    TRIAL_TERRAIN_FACE_LOWER_BANK = 0x8000
};

/* The trial/editor grid is distinct from the campaign's file-layout rows. */
typedef struct TrialMapCell {
    unsigned char terrain, terrain_rotation, object, object_rotation;
    unsigned short heights; /* The high byte is the placed object's height. */
    short action;
    unsigned char terrain_variant;
    /* Cleared by decoding/preview setup and carried by whole-cell copies;
     * no recovered consumer interprets this byte. */
    unsigned char unknown9;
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

/* Each packed byte has a six-bit index and a two-bit quarter-turn rotation.
 * NO_OBJECT is an object sentinel, independent of the shared index mask. */
enum {
    TRIAL_MAP_INDEX_MASK = 63,
    TRIAL_MAP_ROTATION_SHIFT = 6,
    TRIAL_MAP_ROTATION_MASK = 3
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
    unsigned char route[TRIAL_MAP_ROUTE_CAPACITY]; /* Movement or facing/wait commands. */
} TrialMapPlacement;

/* High-nibble tags select special dynamic objects and their terrain actions. */
enum TrialObjectActionKind {
    TRIAL_OBJECT_ACTION_MASK = 0xf000,
    TRIAL_OBJECT_SINKING_FLOOR = 0x1000,
    TRIAL_OBJECT_BREAKING_FLOOR = 0x2000,
    TRIAL_OBJECT_ALARM = 0x3000,
    TRIAL_OBJECT_EXPLOSIVE = 0x9000
};

/* Bits 4..7 select a rendering/interaction variant when the action
 * above does not handle the object. Flame names describe the drawn effect,
 * not an assumed identity of its supporting model. */
enum TrialObjectVariant {
    TRIAL_OBJECT_VARIANT_MASK = 0xf0,
    TRIAL_OBJECT_HIGH_FLAME = 0x10,        /* 2150 units above the origin. */
    TRIAL_OBJECT_LARGE_FLAME = 0x20,       /* 900 units up; scale 4096. */
    TRIAL_OBJECT_DIRECTIONAL_FLAME = 0x30, /* 500 up/forward; directional light. */
    TRIAL_OBJECT_LIGHT = 0x40,             /* Static model with terrain lighting. */
    TRIAL_OBJECT_CONTAINER = 0x50,
    TRIAL_OBJECT_CUTTABLE = 0x60,
    TRIAL_OBJECT_FLAME = 0x70              /* 1150 units up; scale 1024. */
};

/* The low nibble is a footprint except for the container variant, which uses
 * the same bits as a subtype. Patrol eligibility still tests it for any object. */
enum { TRIAL_OBJECT_DETAIL_MASK = 15 };

/* Shapes cover these portions of a 4-by-4 cell grid. FULL omits the ground
 * below the object; NONE creates no object-top collision plane. */
enum TrialObjectFootprintKind {
    TRIAL_FOOTPRINT_NONE = 0,
    TRIAL_FOOTPRINT_CENTER = 1,
    TRIAL_FOOTPRINT_STRIP = 2,
    TRIAL_FOOTPRINT_FULL = 3,
    TRIAL_FOOTPRINT_HALF = 4
};

/* Occupied portions of TerrainNode's 4-by-4 X/Z grid. Bit zero is the
 * low-X/low-Z corner; each higher nibble advances toward high Z. Ground
 * cutouts use the complement, while raised object surfaces use these bits. */
enum TrialObjectFootprintMask {
    TRIAL_FOOTPRINT_CENTER_MASK = 0x0660,
    TRIAL_FOOTPRINT_X_STRIP_MASK = 0x0ff0,
    TRIAL_FOOTPRINT_Z_STRIP_MASK = 0x6666,
    TRIAL_FOOTPRINT_LOW_Z_MASK = 0x00ff,
    TRIAL_FOOTPRINT_LOW_X_MASK = 0x3333,
    TRIAL_FOOTPRINT_HIGH_Z_MASK = 0xff00,
    TRIAL_FOOTPRINT_HIGH_X_MASK = 0xcccc
};

/* These select the campaign container IDs, but trial never drops their items.
 * Every other subtype selects the plain breakable-container ID. */
enum TrialObjectContainerKind {
    TRIAL_CONTAINER_RANDOM_ITEM = 1,
    TRIAL_CONTAINER_ITEM = 2
};

enum { TRIAL_OBJECT_LIGHT_DIRECTIONAL = 0x8000 };

typedef struct TrialObjectDefinition {
    short flags;
    union {
        unsigned short packed; /* Editor brush copies both bytes together. */
        struct {
            unsigned char height; /* 100 world units, or 10 collision units. */
            /* Whole height levels for the palette and selection cursor. */
            unsigned char editor_height;
        } bytes;
    } heights;
} TrialObjectDefinition;

enum { TRIAL_TRAP_TARGET_SELECTED = 1 };

typedef struct TrialTrapTarget {
    short flags; /* Trap category plus TRIAL_TRAP_TARGET_SELECTED. */
    unsigned short cell; /* Row in the high byte, column in the low byte. */
} TrialTrapTarget;

enum {
    TRIAL_COLLISION_COLUMNS = TRIAL_TERRAIN_CHUNK_COLUMNS,
    TRIAL_COLLISION_ROWS = TRIAL_TERRAIN_CHUNK_ROWS,
    TRIAL_COLLISION_CELLS = TRIAL_COLLISION_COLUMNS * TRIAL_COLLISION_ROWS,
    TRIAL_COLLISION_TILE_SIZE = TRIAL_MAP_CELL_SIZE / TERRAIN_COORDINATE_SCALE,
    TRIAL_COLLISION_HEIGHT_STEP = TRIAL_TERRAIN_LEVEL_HEIGHT / TERRAIN_COORDINATE_SCALE,
    TRIAL_COLLISION_HALF_WIDTH = TRIAL_MAP_HALF_WIDTH / TERRAIN_COORDINATE_SCALE,
    TRIAL_COLLISION_HALF_DEPTH = TRIAL_MAP_HALF_DEPTH / TERRAIN_COORDINATE_SCALE,
    TRIAL_COLLISION_CELL_SIZE = TRIAL_TERRAIN_CHUNK_SIZE * TRIAL_COLLISION_TILE_SIZE,
    TRIAL_COLLISION_HALF_TILE_SIZE = TRIAL_COLLISION_TILE_SIZE / 2,
    TRIAL_COLLISION_CHUNK_HALF_TILES = TRIAL_TERRAIN_CHUNK_SIZE * 2
};

/* TerrainMap includes the first cell of its variable-length tail. The fixed
 * trial map reserves sixteen cells in total for the common terrain queries. */
typedef struct TrialCollisionMapStorage {
    TerrainMap terrain;
    TerrainCell extra_cells[TRIAL_COLLISION_CELLS - 1];
} TrialCollisionMapStorage;

extern TrialMapCell TrialMapLayout[TRIAL_MAP_ROWS][TRIAL_MAP_COLUMNS];
extern TrialObjectDefinition TrialObjectDefinitions[TRIAL_OBJECT_MODEL_CAPACITY];
/* Rotation-indexed X/Z offsets: collision units and world units, respectively. */
extern short TrialTrapProbeOffsets[4][2], TrialTrapActionOffsets[4][2];
extern unsigned short TrialFootprintNeighborTests[], TrialFootprintNeighborMasks[];
extern short TrialRectangularFootprints[];
extern ModelInstance *TrialTerrainChunks[TRIAL_TERRAIN_CHUNK_COUNT];
/* Owners retain the complete intervals between independently addressed objects.
 * Their inferred storage extents are not the live theme/archive counts. */
extern ModelInstance *TrialTerrainSourceModels[];
extern TrialTerrainGroup TrialTerrainGroups[];
extern TrialTerrainDefinition TrialTerrainDefinitions[];
/* Linker aliases for the mission record's packed_map and placements members. */
extern TrialPackedCell TrialPackedMap[TRIAL_MAP_ROWS * TRIAL_MAP_COLUMNS];
extern TrialMapPlacement TrialMapPlacements[TRIAL_MAP_PLACEMENT_COUNT];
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
extern short TrialTerrainSlopeSampleOffsets[2][4][3];
/* Bank, face kind, corner; entries are offsets from the cell's light sample. */
extern short TrialTerrainFaceSampleOffsets
    [TRIAL_TERRAIN_FACE_BANK_COUNT][TRIAL_TERRAIN_FACE_KIND_COUNT][4];
extern short TrialTerrainShadeChannels[TRIAL_TERRAIN_FACE_BANK_COUNT][TRIAL_TERRAIN_FACE_LEVEL_COUNT];
extern char TrialMapResourcePath[TRIAL_RESOURCE_PATH_BYTES];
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
                             short count, short view);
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
