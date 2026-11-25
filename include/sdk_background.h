#ifndef TENCHU2_SDK_BACKGROUND_H
#define TENCHU2_SDK_BACKGROUND_H

#include "sdk_sprite.h"
#include "sdk_view.h"

/* Internal 28-byte background tile descriptor, recovered from T2's callers. */
typedef struct GsBackgroundTile {
    unsigned char code, r, g, b;
    unsigned short tpage, clut;
    unsigned char u, v;
    short x, y, w, h, mx, my;
    unsigned short flag;
    int transformed;
} GsBackgroundTile;

/* These three descriptive names identify the complete internal packet bodies.
 * Their first argument points past the DMA tag, at the primitive's RGB word. */
void GsBuildBackgroundPacket(void *payload, GsBackgroundTile *tile, MATRIX *matrix);
void GsTransformBackgroundTile(void *payload, GsBackgroundTile *tile, MATRIX *matrix);
void GsWriteBackgroundTile(void *payload, GsBackgroundTile *tile);
VECTOR *ApplyMatrix(MATRIX *matrix, SVECTOR *input, VECTOR *output);
int gte_scale_matrix(MATRIX *matrix, short x, short y, short z);

#endif
