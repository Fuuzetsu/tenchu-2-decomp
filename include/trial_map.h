#ifndef TENCHU2_TRIAL_MAP_H
#define TENCHU2_TRIAL_MAP_H

#include "map_object.h"
#include "terrain.h"
#include "file.h"

/* The trial/editor grid is distinct from the campaign's file-layout rows. */
typedef struct TrialMapCell {
    unsigned char terrain, terrain_rotation, object, object_rotation;
    unsigned short heights; /* The high byte is the placed object's height. */
    short action;
    unsigned char terrain_variant, unknown9, terrain_model, placement;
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
    unsigned char shade[11];
    unsigned char unknownb;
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

extern TrialMapCell TrialMapLayout[32][32];
extern TrialObjectDefinition TrialObjectDefinitions[];
/* Rotation-indexed X/Z offsets: collision units and world units, respectively. */
extern short TrialTrapProbeOffsets[4][2], TrialTrapActionOffsets[4][2];
extern unsigned short TrialFootprintNeighborTests[], TrialFootprintNeighborMasks[];
extern short TrialRectangularFootprints[];
extern ModelInstance *TrialTerrainModels[16];
extern ModelInstance *TrialTerrainSourceModels[];
extern TrialTerrainGroup TrialTerrainGroups[];
extern TrialTerrainDefinition TrialTerrainDefinitions[];
extern TrialPackedCell TrialPackedMap[32 * 32];
extern TrialMapPlacement TrialMapPlacements[20];
extern ModelHeader TrialTerrainHeaderTemplate;
extern const TrialTerrainBounds TrialTerrainChunkBounds;
extern short TrialTerrainScreenLimits[6][2];
extern short TrialTerrainGroupCount, TrialTerrainModelCount, TrialTerrainChunkCount;
extern short TrialLayoutObjectCount, TrialPlacementCount;
extern PointerBundle *TrialTerrainModelArchive, *TrialObjectModelArchive;
extern TrialTerrainLightSamples *TrialTerrainWorkspace;
/* Cells retain pointers into this allocated node array until FreeTrialMap. */
extern TerrainNode *TrialCollisionNodes;
extern TrialCollisionMapStorage TrialCollisionMap;
extern short TrialTerrainLightHeights[11], TrialTerrainLightMaskOffsets[16];
extern unsigned char TrialTerrainLightBase[11];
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
void FindTrialTerrainVariant(short terrain, unsigned char *model,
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
