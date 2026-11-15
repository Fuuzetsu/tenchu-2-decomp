#include "model_fragment.h"
#include "gpu_packets.h"
#include "model_draw.h"

void *memset(void *destination, int value, unsigned int size);

int DrawModelFragments(ModelFragments *system, VECTOR *velocity)
{
    GsCOORDINATE2 coordinate;
    MATRIX matrix;
    MATRIX rotation = { { {4096, 0, 0}, {0, 4096, 0}, {0, 0, 4096} }, {0, 0, 0} };
    ModelFragment *fragment;
    POLY_GT3 *triangle;
    POLY_GT4 *quad;
    int i, depth;

    memset(&coordinate, 0, sizeof(coordinate));
    fragment = system->fragments;
    for (i = 0; i < system->count; fragment++, i++) {
        coordinate.flg = 0;
        coordinate.coord = fragment->matrix;
        GsGetLs(&coordinate, &matrix);
        GsSetLsMatrix(&matrix);
        if (!fragment->is_quad) {
            depth = RotTransPers3(&fragment->vertices[0], &fragment->vertices[1],
                        &fragment->vertices[2], (long *)&fragment->polygon.triangle.x0,
                        (long *)&fragment->polygon.triangle.x1,
                        (long *)&fragment->polygon.triangle.x2, 0, 0);
            if (depth < 8192) {
                triangle = (POLY_GT3 *)GsGetWorkBase();
                *triangle = fragment->polygon.triangle;
                addPrim(CurrentOrderingTable->org + (depth >> 2), triangle);
                GsSetWorkBase((unsigned char *)(triangle + 1));
            }
        } else {
            depth = RotTransPers4(&fragment->vertices[0], &fragment->vertices[1],
                        &fragment->vertices[2], &fragment->vertices[3],
                        (long *)&fragment->polygon.quad.x0,
                        (long *)&fragment->polygon.quad.x1,
                        (long *)&fragment->polygon.quad.x2,
                        (long *)&fragment->polygon.quad.x3, 0, 0);
            if (depth < 8192) {
                quad = (POLY_GT4 *)GsGetWorkBase();
                *quad = fragment->polygon.quad;
                addPrim(CurrentOrderingTable->org + (depth >> 2), quad);
                GsSetWorkBase((unsigned char *)(quad + 1));
            }
        }
        RotMatrixX(-fragment->velocity.spin, &rotation);
        MulMatrix(&fragment->matrix, &rotation);
        fragment->matrix.t[0] += fragment->velocity.vx + velocity->vx;
        fragment->matrix.t[1] += fragment->velocity.vy + velocity->vy;
        fragment->matrix.t[2] += fragment->velocity.vz + velocity->vz;
        fragment->velocity.vy += system->gravity;
    }
    return 0;
}
