#include "model_fragment.h"
#include "gpu_packets.h"
#include "memory.h"

int rand(void);

/* Sample one texture-coordinate component with an eight-bit random fraction. */
static inline int RandomEdgeCoordinate(const unsigned char *start,
                                       const unsigned char *end)
{
    return *start + (((-*start + *end) * (rand() & 255)) >> 8);
}

ModelFragments *CreateModelFragments(ModelInstance *model, VECTOR *bounds,
                                    VECTOR *velocity, short speed, short gravity)
{
    SVECTOR centroid;
    VECTOR right, up, direction, center;
    ModelFragments *system;
    ModelFragment *fragment;
    ModelHeader *header = model->header;
    ModelFace *face;
    int i, face_number, random, column, row;
    int fragment_count = MODEL_FRAGMENT_COUNT;

    system = valloc(sizeof(*system));
    fragment = system->fragments;
    system->count = fragment_count;
    system->gravity = gravity;
    PushMatrix();
    face = header->faces;
    /* This unused midpoint calculation is present in the retail routine. */
    setVector(&center, (bounds[0].vx + bounds[1].vx) >> 1,
              (bounds[0].vy + bounds[1].vy) >> 1,
              (bounds[0].vz + bounds[1].vz) >> 1);
    face_number = 1;
    /* Spread the fixed pool over one-based face thresholds. Keep the original
     * integer division and strict boundary test after each fragment. */
    for (i = 0; i < fragment_count; i++) {
        fragment->is_quad = 0;
        setPolyGT3(&fragment->polygon.triangle);
        /* Retail overwrites u0 for all six samples, leaving the other UVs intact. */
        fragment->polygon.triangle.u0 = RandomEdgeCoordinate(&face->uv[0][0], &face->uv[1][0]);
        fragment->polygon.triangle.u0 = RandomEdgeCoordinate(&face->uv[0][1], &face->uv[1][1]);
        fragment->polygon.triangle.u0 = RandomEdgeCoordinate(&face->uv[1][0], &face->uv[2][0]);
        fragment->polygon.triangle.u0 = RandomEdgeCoordinate(&face->uv[1][1], &face->uv[2][1]);
        fragment->polygon.triangle.u0 = RandomEdgeCoordinate(&face->uv[2][0], &face->uv[0][0]);
        fragment->polygon.triangle.u0 = RandomEdgeCoordinate(&face->uv[2][1], &face->uv[0][1]);
        setRGB0(&fragment->polygon.triangle,
                face->shade[0][0], face->shade[0][0], face->shade[0][0]);
        setRGB1(&fragment->polygon.triangle,
                face->shade[1][0], face->shade[1][0], face->shade[1][0]);
        setRGB2(&fragment->polygon.triangle,
                face->shade[2][0], face->shade[2][0], face->shade[2][0]);
        fragment->polygon.triangle.tpage = face->texture_page;
        fragment->polygon.triangle.clut = face->palette;
        fragment->matrix = IdentityMatrix;
        column = ((i & 7) * 2) + 1;
        row = (i >> 2) | 1;
        random = rand();
        fragment->matrix.t[0] = bounds[0].vx + ((bounds[1].vx * column) >> 4);
        fragment->matrix.t[1] = bounds[0].vy + ((bounds[1].vy * (random & 15)) >> 4);
        fragment->matrix.t[2] = bounds[0].vz + ((bounds[1].vz * row) >> 4);
        fragment->vertices[0].vx = (rand() & 511) - 256;
        fragment->vertices[0].vz = (rand() & 511) - 256;
        fragment->vertices[0].vy = 0;
        fragment->vertices[1].vx = (rand() & 511) - 256;
        fragment->vertices[1].vz = (rand() & 511) - 256;
        fragment->vertices[1].vy = 0;
        fragment->vertices[2].vx = (rand() & 511) - 256;
        fragment->vertices[2].vz = (rand() & 511) - 256;
        fragment->vertices[2].vy = 0;
        centroid.vx = (fragment->vertices[0].vx + fragment->vertices[1].vx +
                       fragment->vertices[2].vx) / 3;
        centroid.vz = (fragment->vertices[0].vz + fragment->vertices[1].vz +
                       fragment->vertices[2].vz) / 3;
        fragment->vertices[0].vx -= centroid.vx;
        fragment->vertices[1].vx -= centroid.vx;
        fragment->vertices[2].vx -= centroid.vx;
        fragment->vertices[0].vz -= centroid.vz;
        fragment->vertices[1].vz -= centroid.vz;
        fragment->vertices[2].vz -= centroid.vz;
        direction.vx = velocity->vx + (rand() & 1023) - 512;
        direction.vy = velocity->vy + (rand() & 1023) - 512;
        direction.vz = velocity->vz + (rand() & 1023) - 512;
        VectorNormal(&direction, &direction);
        if (direction.vx == 0 && direction.vz == 0) {
            setVector(&up, 0, 0, -direction.vy);
        } else {
            setVector(&up, 0, -4096, 0);
        }
        OuterProduct12(&up, &direction, &right);
        VectorNormal(&right, &right);
        OuterProduct12(&direction, &right, &up);
        VectorNormal(&up, &up);
        fragment->matrix.m[0][0] = right.vx;
        fragment->matrix.m[0][1] = right.vy;
        fragment->matrix.m[0][2] = right.vz;
        fragment->matrix.m[1][0] = up.vx;
        fragment->matrix.m[1][1] = up.vy;
        fragment->matrix.m[1][2] = up.vz;
        fragment->matrix.m[2][0] = direction.vx;
        fragment->matrix.m[2][1] = direction.vy;
        fragment->matrix.m[2][2] = direction.vz;
        fragment->velocity.vx = (direction.vx * speed) >> 12;
        fragment->velocity.vy = (direction.vy * speed) >> 12;
        fragment->velocity.vz = (direction.vz * speed) >> 12;
        fragment->velocity.spin = -22;
        fragment++;
        if ((face_number * fragment_count) / header->face_count < i) {
            face++;
            face_number++;
        }
    }
    PopMatrix();
    return system;
}
