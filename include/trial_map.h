#ifndef TENCHU2_TRIAL_MAP_H
#define TENCHU2_TRIAL_MAP_H

#include "map_object.h"
#include "terrain.h"

/* The trial/editor grid is distinct from the campaign's file-layout rows. */
typedef struct TrialMapCell {
    unsigned char terrain, terrain_rotation, object, object_rotation;
    unsigned short heights; /* The high byte is the placed object's height. */
    short action;
    unsigned short unknown8, unknowna;
} TrialMapCell;

typedef struct TrialObjectDefinition {
    short flags;
    unsigned char height, unknown3;
} TrialObjectDefinition;

typedef struct TrialTrapTarget {
    short flags; /* Low bit records an already selected target. */
    unsigned short cell; /* Row in the high byte, column in the low byte. */
} TrialTrapTarget;

extern TrialMapCell TrialMapLayout[32][32];
extern TrialObjectDefinition TrialObjectDefinitions[];
extern short TrialTrapProbeOffsets[][2], TrialTrapActionOffsets[][2];
extern unsigned short TrialFootprintNeighborTests[], TrialFootprintNeighborMasks[];
extern short TrialRectangularFootprints[];
extern ModelInstance *TrialTerrainModels[16];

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

#endif
