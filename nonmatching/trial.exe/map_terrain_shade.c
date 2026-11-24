#include "trial_map.h"

int abs(int value);

void ShadeTrialTerrainModel(int row, int column, int x, int y, int z,
                           int rotation)
{
    int i = 0, j, distance, dx, dy, dz, direction;
    ModelInstance *model;
    ModelFace *face;
    SVECTOR *vertices, *vertex;

    model = TrialTerrainModels[row * 4 + column];
    face = model->header->faces;
    vertices = model->header->parts[0].vertices;

    for (; i < model->header->face_count; i++, face++) {
        for (j = 0; j < 4; j++) {
            if (face->vertex_offset[j] == -1)
                continue;
            vertex = &vertices[face->vertex_offset[j] >> 3];
            if (vertex->vy > 0)
                continue;
            if (rotation & 0x8000) {
                direction = rotation & 0x7fff;
                if (direction == 0 && vertex->vz > z)
                    continue;
                if (direction == 0x400 && vertex->vx > x)
                    continue;
                if (direction == 0x800 && vertex->vz < z)
                    continue;
                if (direction == 0xc00 && vertex->vx < x)
                    continue;
            }
            if ((face->texture_page & 0xe00) == 0x800) {
                distance = abs(vertex->vx - x) / 500 +
                           abs(vertex->vy - y) / 1000 + abs(vertex->vz - z) / 500;
                if (distance < 2)
                    distance = 2;
                if (distance < 8)
                    face->shade[j][0] = face->shade[j][1] = 1 - distance;
            } else {
                dx = abs(vertex->vx - x) / 500;
                dy = abs(vertex->vy - y) / 500;
                dz = abs(vertex->vz - z) / 500;
                if (dx >= 3 || dz >= 3)
                    continue;
                distance = dx + dy + dz;
                if (distance < 2)
                    distance = 2;
                if (distance < 10)
                    face->shade[j][0] = face->shade[j][1] = 1 - distance;
            }
        }
    }
}
