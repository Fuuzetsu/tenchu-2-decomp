#ifndef TENCHU2_MODEL_DRAW_H
#define TENCHU2_MODEL_DRAW_H

#include "model.h"
#include "graphics.h"

typedef struct ProjectedVertex {
    short x, y;
    unsigned short depth, flags;
} ProjectedVertex;

extern SVECTOR ProjectionOrigin;
extern int ModelDepthLimit;
extern ProjectedVertex *ModelVertexBuffer;
extern ProjectedVertex ModelVertexStorage[1024];
extern short ModelDrawMode;
extern short ModelOrderingBias;
extern short DrawingPage;
extern unsigned char DrawPackets[2][0x14000];

int ProjectModelPoint(GsCOORDINATE2 *coordinate, long *screen);
int DrawProjectedSprite(GsCOORDINATE2 *coordinate, GsSPRITE *sprite);
int DrawModelInstance(ModelInstance *model);
void ProjectModelVertices(ModelPartHeader *part);
void ProjectModelVerticesClamped(ModelPartHeader *part);
void ProjectModelVerticesSoftware(ModelPartHeader *part, MATRIX *matrix);
void DrawModelFaces(ModelHeader *header);

void GsGetLs(GsCOORDINATE2 *coordinate, MATRIX *matrix);
void GsSetLsMatrix(MATRIX *matrix);
unsigned char *GsGetWorkBase(void);
long RotTransPers(SVECTOR *vector, long *screen, long *perspective, long *flags);

#endif
