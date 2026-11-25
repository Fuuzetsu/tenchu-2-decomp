#include "sdk_background.h"

void GsTransformBackgroundTile(void *payload, GsBackgroundTile *tile, MATRIX *matrix)
{
    POLY_FT4 *packet = (POLY_FT4 *)((unsigned char *)payload - 4);
    SVECTOR point;
    VECTOR transformed;
    int u[4], v[4];
    int x = tile->x + GsORGOFSX;
    int y = tile->y + GsORGOFSY;

    if (tile->flag & 1) {
        v[0] = v[1] = tile->v + tile->h - 1;
        v[2] = v[3] = tile->v;
    } else {
        v[0] = v[1] = tile->v;
        v[2] = v[3] = tile->v + tile->h - 1;
    }
    if (tile->flag & 2) {
        u[0] = u[2] = tile->u + tile->w - 1;
        u[1] = u[3] = tile->u;
    } else {
        u[0] = u[2] = tile->u;
        u[1] = u[3] = tile->u + tile->w - 1;
    }
    packet->code = tile->code;
    packet->r0 = tile->r;
    packet->g0 = tile->g;
    packet->b0 = tile->b;
    packet->tpage = tile->tpage;
    packet->clut = tile->clut;
    point.vx = tile->mx;
    point.vy = tile->my;
    point.vz = 0;
    ApplyMatrix(matrix, &point, &transformed);
    packet->x0 = (unsigned short)transformed.vx + x;
    packet->y0 = (unsigned short)transformed.vy + y;
    packet->u0 = u[0];
    packet->v0 = v[0];
    point.vx = tile->mx + tile->w;
    ApplyMatrix(matrix, &point, &transformed);
    packet->x1 = (unsigned short)transformed.vx + x;
    packet->y1 = (unsigned short)transformed.vy + y;
    packet->u1 = u[1];
    packet->v1 = v[1];
    /* The original visits corners 0, 1, 3, 2. Reload only the changed axis;
     * packet/input overlap can affect subsequent descriptor reads. */
    point.vy = tile->my + tile->h;
    ApplyMatrix(matrix, &point, &transformed);
    packet->x3 = (unsigned short)transformed.vx + x;
    packet->y3 = (unsigned short)transformed.vy + y;
    packet->u3 = u[3];
    packet->v3 = v[3];
    point.vx = tile->mx;
    ApplyMatrix(matrix, &point, &transformed);
    packet->x2 = (unsigned short)transformed.vx + x;
    packet->y2 = (unsigned short)transformed.vy + y;
    packet->u2 = u[2];
    packet->v2 = v[2];
}
