#ifndef TENCHU2_TERRAIN_H
#define TENCHU2_TERRAIN_H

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
    short y;
    unsigned char unknown02[14];
} TerrainNode;

extern short TerrainAvoidWater;
extern TerrainNode *TerrainCurrentNode, *TerrainLastNode;
extern short TerrainEscapeDirections[][2];
extern short TerrainWallAngles[];
extern short TerrainCorners[4][2];
extern unsigned char TerrainBlockedTransitions[16];
extern unsigned short TerrainMaterial, TerrainOptions;
extern TerrainProbe TerrainDefaultProbe;

int GetTerrainHeight(int x, int y, int z, short mode);
TerrainProbe *ProbeTerrain(int x, int y, int z, short width, TerrainProbe *result);
short GetTerrainEffect(TerrainProbe *probe);

#endif
