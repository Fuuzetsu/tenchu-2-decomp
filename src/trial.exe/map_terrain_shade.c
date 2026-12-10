#include "trial_map.h"

int abs(int value);

void ShadeTrialTerrainModel(int row, int column, int x, int y, int z,
                           int rotation)
{
    int i = 0, j, distance, dx, dy, dz, mode;
    int directional;
    unsigned short packed_rotation = rotation;
    ModelInstance *model;
    ModelFace *faces, *face;
    SVECTOR *vertices, *vertex;

    model = TrialTerrainChunks[row * TRIAL_TERRAIN_CHUNK_COLUMNS + column];
    faces = model->header->faces;
    vertices = model->header->parts[0].vertices;

    for (; i < model->header->face_count; i++) {
        directional = (short)packed_rotation & TRIAL_OBJECT_LIGHT_DIRECTIONAL;
        face = &faces[i];
        for (j = 0; j < 4; j++) {
            if (face->vertex_offset[j] == -1)
                continue;
            vertex = &vertices[face->vertex_offset[j] >> 3];
            if (vertex->vy > 0)
                continue;
            if (directional) {
                mode = packed_rotation & 0x7fff;
                if (mode == 0 && vertex->vz > z)
                    continue;
                if (mode == 0x400 && vertex->vx > x)
                    continue;
                if (mode == 0x800 && vertex->vz < z)
                    continue;
                if (mode == 0xc00 && vertex->vx < x)
                    continue;
            }
            /* Reuse the facing selector for the material comparison. */
            mode = 0x800;
            if ((face->texture_page & 0xe00) == mode) {
                distance = abs(vertex->vx - x) / 500 +
                           abs(vertex->vy - y) / 1000 + abs(vertex->vz - z) / 500;
                if (distance < 2)
                    distance = 2;
                if (distance >= 8)
                    continue;
            } else {
                dx = abs(vertex->vx - x) / 500;
                dy = abs(vertex->vy - y) / 500;
                dz = abs(vertex->vz - z) / 500;
                if (dx >= 3 || dz >= 3)
                    continue;
                distance = dx + dy + dz;
                if (distance < 2)
                    distance = 2;
                if (distance >= 10)
                    continue;
            }
            face->shade[j][0] = face->shade[j][1] = 1 - distance;
        }
    }
}
