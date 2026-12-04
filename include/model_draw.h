#ifndef TENCHU2_MODEL_DRAW_H
#define TENCHU2_MODEL_DRAW_H

#include "model.h"
#include "graphics.h"

typedef struct ProjectedVertex {
    short x, y;
    unsigned short depth, flags;
} ProjectedVertex;

/* Modes 0/1/6 project every part with the object color bank. Modes 2..5
 * use the first part and world colors. The face dispatcher has seven pairs
 * of handlers; masked values 7..15 remain unchecked. */
enum ModelDrawModeValue {
    MODEL_DRAW_TEXTURED = 0,
    MODEL_DRAW_FADED = 1,
    MODEL_DRAW_TERRAIN_BLEND = 2,
    MODEL_DRAW_TERRAIN_OPAQUE = 3,
    MODEL_DRAW_SKY = 4,
    MODEL_DRAW_BACKDROP = 5,
    MODEL_DRAW_WIREFRAME = 6,
    MODEL_DRAW_MODE_MASK = 15,
    /* Leave projected vertices without the screen/depth rejection flags. */
    MODEL_DRAW_SKIP_VERTEX_CLIP = 0x4000,
    /* Bypass both the object-origin test and packet-space check in 0/1/6. */
    MODEL_DRAW_SKIP_OBJECT_CHECKS = 0x8000
};

/* Terrain modes subdivide near faces and fade distant faces. BLEND also
 * permits semitransparency unless the face's texture-page bit 15 forbids it.
 * SKY/BACKDROP quads use the far ordering slot; their triangles still use
 * the ordinary textured handler. BACKDROP uses the software projector. */

extern SVECTOR ProjectionOrigin;
extern int ModelDepthLimit;
extern ProjectedVertex *ModelVertexBuffer;
extern ProjectedVertex ModelVertexStorage[1024];
extern short ModelDrawMode;
extern short ModelOrderingBias;
extern short DrawingPage;
extern unsigned char DrawPackets[DRAW_BUFFER_COUNT][DRAW_BUFFER_BYTES];

int ProjectModelPoint(GsCOORDINATE2 *coordinate, long *screen);
int DrawProjectedSprite(GsCOORDINATE2 *coordinate, GsSPRITE *sprite);
int DrawModelInstance(ModelInstance *model);
void ProjectModelVertices(ModelPartHeader *part);
void ProjectModelVerticesClamped(ModelPartHeader *part);
void ProjectModelVerticesSoftware(ModelPartHeader *part, MATRIX *matrix);
void DrawModelFaces(ModelHeader *header);

void GsGetLs(GsCOORDINATE2 *coordinate, MATRIX *matrix);
long RotTransPers(SVECTOR *vector, long *screen, long *perspective, long *flags);

#endif
