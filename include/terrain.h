#ifndef TENCHU2_TERRAIN_H
#define TENCHU2_TERRAIN_H

typedef struct TerrainProbe {
    int floor, height;
    unsigned short material;
    short blocked;
    unsigned int edge_steps; /* combined lower/higher corner masks */
} TerrainProbe;

typedef struct TerrainNode {
    short y;
    unsigned char unknown02[14];
} TerrainNode;

extern short TerrainAvoidWater;
extern TerrainNode *TerrainCurrentNode, *TerrainLastNode;
extern short TerrainEscapeDirections[][2];
extern short TerrainWallAngles[];

int GetTerrainHeight(int x, int y, int z, short mode);
TerrainProbe *ProbeTerrain(int x, int y, int z, short width, TerrainProbe *result);
short GetTerrainEffect(TerrainProbe *probe);

#endif
