#include "sdk_background.h"

void GsWriteBackgroundTile(void *payload, GsBackgroundTile *tile)
{
    POLY_FT4 *packet = (POLY_FT4 *)((unsigned char *)payload - 4);
    int u[4], v[4], i;
    unsigned short clut, width;
    int x = tile->x + tile->mx + GsORGOFSX;
    int y = tile->y + tile->my + GsORGOFSY;

    if (tile->flag & 1) {
        v[0] = v[1] = tile->v + tile->h - 1;
        v[2] = v[3] = tile->v - 1;
    } else {
        v[0] = v[1] = tile->v;
        v[2] = v[3] = tile->v + tile->h;
    }
    if (tile->flag & 2) {
        u[0] = u[2] = tile->u + tile->w - 1;
        u[1] = u[3] = tile->u - 1;
    } else {
        u[0] = u[2] = tile->u;
        u[1] = u[3] = tile->u + tile->w;
    }
    /* Unlike transformed tiles, this path clamps UVs and uses the outer
     * rectangle edges (including -1 at the flipped origin). */
    for (i = 0; i < 4; i++) {
        if (u[i] < 0) u[i] = 0;
        if (v[i] < 0) v[i] = 0;
        if (u[i] > 255) u[i] = 255;
        if (v[i] > 255) v[i] = 255;
    }
    packet->code = tile->code;
    packet->r0 = tile->r;
    packet->g0 = tile->g;
    packet->b0 = tile->b;
    packet->tpage = tile->tpage;
    clut = tile->clut;
    packet->x0 = x;
    packet->y0 = y;
    packet->clut = clut;
    packet->u0 = u[0];
    packet->v0 = v[0];
    width = tile->w;
    packet->y1 = y;
    packet->x1 = x + width;
    packet->u1 = u[1];
    packet->x2 = x;
    packet->v1 = v[1];
    packet->y2 = y + (unsigned short)tile->h;
    packet->u2 = u[2];
    packet->v2 = v[2];
    packet->x3 = x + (unsigned short)tile->w;
    packet->y3 = y + (unsigned short)tile->h;
    packet->u3 = u[3];
    packet->v3 = v[3];
}
