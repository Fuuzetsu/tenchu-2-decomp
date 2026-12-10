#ifndef TENCHU2_TERRAIN_H
#define TENCHU2_TERRAIN_H

#include "geometry.h"

/* Stored terrain positions/heights use one unit per ten world units. */
enum { TERRAIN_COORDINATE_SCALE = 10 };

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

/* Flat holes stop the node search; masked-rectangle holes allow later nodes.
 * These two high bits also encode the slope axis, so 0x4000 is not an
 * independent cutout flag when testing a slope. */
enum TerrainShape {
    TERRAIN_FLAT = 0,
    TERRAIN_MASKED_RECTANGLE = 0x4000,
    TERRAIN_SLOPE_X = 0x8000,
    TERRAIN_SLOPE_Z = 0xc000,
    TERRAIN_SHAPE_MASK = 0xc000,
    TERRAIN_SLOPED = 0x8000
};

enum TerrainCoverage {
    TERRAIN_COVERAGE_EMPTY = 0,
    TERRAIN_COVERAGE_FULL = -1,
    TERRAIN_MASK_AXIS_CELLS = 4
};

/* Wall rebounds ignore corner material transitions and large flat step-ups.
 * The center transition, missing floors and water avoidance still apply. */
enum TerrainProbeOption {
    TERRAIN_PROBE_WALL_REBOUND = 1
};

typedef struct TerrainProbe {
    int floor, height;
    unsigned short material;
    short blocked; /* Four corner bits, in TerrainCorners order. */
    union {
        unsigned int all;
        struct { unsigned short lower, higher; } side;
    } steps;
} TerrainProbe;

typedef struct TerrainNode {
    /* Coordinates are world coordinates divided by TERRAIN_COORDINATE_SCALE.
     * X/Z upper bounds are exclusive. */
    short y, dy;
    short x1, z1, x2, z2;
    short material;
    /* Row-major 4-by-4 occupancy, Z rows then X columns. Keep signed loads
     * and arithmetic right shifts, including out-of-range shift behavior. */
    short coverage_mask;
} TerrainNode;

typedef struct TerrainCell {
    short minimum, maximum, count;
    short starts[3]; /* First node index for each upper height quarter. */
    TerrainNode *nodes;
} TerrainCell;

typedef struct TerrainMap {
    /* Unread by GAME; shipped MCD values vary. Trial publication sets zero. */
    unsigned int unknown00;
    short origin_x, origin_z, columns, rows, cell_size, cell_count;
    TerrainCell cells[1];
} TerrainMap;

enum TerrainHeightMode {
    /* Base ignores coverage and slope; uncached changes only cache reuse. */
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
/* Material bits 12..13 index these four-by-four matrices. Their category
 * identities remain unresolved; they are separate from class and shape. */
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
/* Positive count uses direction as a step. Zero normalizes and derives count
 * from length; negative count normalizes and selects the fixed 62-step limit. */
VECTOR *TraceTerrainRay(VECTOR *position, SVECTOR *direction, short count);
VECTOR *TraverseTerrainRay(VECTOR *position, SVECTOR *direction, short count);

#endif
