#ifndef TENCHU2_TERRAIN_H
#define TENCHU2_TERRAIN_H

#include "geometry.h"

/* The middle nibble is a class, not independent flags: SUBMERGED combines
 * the BLOCKER/WATER bits. Keep partial-bit tests distinct from class equality. */
enum TerrainClass {
    TERRAIN_GROUND = 0,
    TERRAIN_BLOCKER = 0x100,
    TERRAIN_WATER = 0x200,
    TERRAIN_SUBMERGED = 0x300,
    TERRAIN_EFFECT = 0x400,
    TERRAIN_CLASS_MASK = 0xf00
};

enum TerrainShape {
    TERRAIN_SLOPE_X = 0x8000,
    TERRAIN_SLOPE_Z = 0xc000,
    TERRAIN_SHAPE_MASK = 0xc000,
    TERRAIN_SLOPED = 0x8000
};

typedef struct TerrainProbe {
    int floor, height;
    unsigned short material;
    short blocked;
    union {
        unsigned int all;
        struct { unsigned short lower, higher; } side;
    } steps;
} TerrainProbe;

typedef struct TerrainNode {
    short y, dy;
    short x1, z1, x2, z2;
    short material, division;
} TerrainNode;

typedef struct TerrainCell {
    short minimum, maximum, count;
    short starts[3];
    TerrainNode *nodes;
} TerrainCell;

typedef struct TerrainMap {
    unsigned int unknown00;
    short origin_x, origin_z, columns, rows, cell_size, cell_count;
    TerrainCell cells[1];
} TerrainMap;

enum TerrainHeightMode {
    TERRAIN_HEIGHT_BASE = 0,
    TERRAIN_HEIGHT_SURFACE = 1,
    TERRAIN_HEIGHT_UNCACHED = 2,
    TERRAIN_HEIGHT_RELATIVE = 3
};

#define TERRAIN_MISSING ((int)0x80000000)

extern short TerrainAvoidWater;
extern short TerrainEffectsDisabled;
extern TerrainNode *TerrainCurrentNode, *TerrainLastNode;
extern short TerrainEscapeDirections[][2];
extern short TerrainWallAngles[];
extern short TerrainCorners[4][2];
extern short SwimProbeCorners[4][2];
extern short CorpseProbeCorners[4][2];
extern unsigned char TerrainBlockedTransitions[16];
extern unsigned char TerrainLedgeTransitions[16];
extern unsigned short TerrainMaterial, TerrainOptions;
extern TerrainProbe TerrainDefaultProbe;
extern TerrainMap *CurrentTerrain;
extern int TerrainNodeIndex;
extern VECTOR TerrainRayPosition, TerrainTraversalPosition;
extern char TerrainMapFileFormat[], TerrainMap2FileFormat[], TerrainMap3FileFormat[];
extern char TerrainStageDirectory[];

void InitTerrain(short map);
int GetTerrainHeight(int x, int y, int z, short mode);
TerrainProbe *ProbeTerrain(int x, int y, int z, short width, TerrainProbe *result);
short GetTerrainEffect(TerrainProbe *probe);
VECTOR *TraceTerrainRay(VECTOR *position, SVECTOR *direction, short count);
VECTOR *TraverseTerrainRay(VECTOR *position, SVECTOR *direction, short count);

#endif
