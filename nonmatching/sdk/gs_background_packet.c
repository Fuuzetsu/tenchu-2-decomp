#include "sdk_background.h"

void GsBuildBackgroundPacket(void *payload, GsBackgroundTile *tile, MATRIX *matrix)
{
    if (tile->transformed)
        GsTransformBackgroundTile(payload, tile, matrix);
    else
        GsWriteBackgroundTile(payload, tile);
}
