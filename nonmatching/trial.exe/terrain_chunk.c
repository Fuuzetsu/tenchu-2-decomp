#include "trial_map.h"
#include "memory.h"

void *memset(void *destination, int value, unsigned int size);

typedef struct TrialTerrainVertex {
    SVECTOR position; /* Source pad, then a keep flag or packed index. */
    struct TrialTerrainVertex *shared;
} TrialTerrainVertex;

ModelInstance *BuildTrialTerrainChunk(short column, short row)
{
    ModelFace faces[44];
    TrialTerrainVertex *tiles[64], *vertex, *other, *reference;
    TrialMapCell *cell, *neighbor;
    TrialTerrainCorners corner_x, corner_z;
    SVECTOR *scratch_vertex = (SVECTOR *)0x1f800000;
    ModelFace *scratch_face = (ModelFace *)0x1f800008;
    TrialTerrainBounds bounds = TrialTerrainChunkBounds;
    ModelHeader *header;
    SVECTOR *output_vertex;
    ModelFace *output_face;
    int x, z, i, j, corner, size;
    short vertex_capacity = 0, face_capacity = 0;
    short vertex_count, face_count = 0, remainder, found;

    /* Rotate the four X/Z corners, keeping each source height and pad word. */
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[row + z][column];
        for (x = 0; x < 8; x++, cell++) {
            vertex_capacity += TrialTerrainSourceModels[cell->terrain]->header->vertex_count;
            face_capacity += TrialTerrainSourceModels[cell->terrain]->header->face_count;
            size = TrialTerrainSourceModels[cell->terrain]->header->vertex_count *
                sizeof(TrialTerrainVertex);
            vertex = valloc(size);
            tiles[z * 8 + x] = vertex;
            memset(vertex, 0, size);
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++, vertex++) {
                *scratch_vertex = TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertices[i];
                corner_x = TrialTerrainCornerX;
                corner_z = TrialTerrainCornerZ;
                if (scratch_vertex->vx < 0)
                    corner = scratch_vertex->vz > 0 ? 0 : 3;
                else
                    corner = scratch_vertex->vz > 0 ? 1 : 2;
                scratch_vertex->vx = corner_x.value[(corner + cell->terrain_rotation) & 3];
                scratch_vertex->vz = corner_z.value[(corner + cell->terrain_rotation) & 3];
                scratch_vertex->vx += x * 2000 - 7000;
                scratch_vertex->vz += 7000 - z * 2000;
                vertex->position = *scratch_vertex;
            }
        }
    }
    remainder = vertex_capacity % 3;
    if (remainder)
        vertex_capacity += 3 - remainder;
    size = sizeof(ModelHeader) + vertex_capacity * sizeof(SVECTOR) +
        face_capacity * sizeof(ModelFace);
    header = valloc(size);
    memset(header, 0, size);

    /* The above search still runs after a left match. It may replace the link,
     * leaving the previously selected left vertex marked for retention. */
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[row + z][column];
        for (x = 0; x < 8; x++, cell++) {
            vertex = tiles[z * 8 + x];
            if (x == 0 && z == 0) {
                /* Seed the first tile before either sharing direction exists. */
                for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                     i++, vertex++) {
                    if (((vertex->position.vy == 1000 && (cell->heights & 255) != 1) ||
                         (vertex->position.vy == 3000 && (cell->heights & 255) != 3) ||
                         (vertex->position.vy == -1000 && (cell->heights >> 8) != 1) ||
                         (vertex->position.vy == -3000 && (cell->heights >> 8) != 3)) &&
                        vertex->position.vx != bounds.min_x &&
                        vertex->position.vz != bounds.max_z &&
                        !(cell->action == 2 &&
                          (((cell->heights >> 8) == 2 && vertex->position.vy == -1000) ||
                           ((cell->heights >> 8) == 4 && vertex->position.vy == -3000))) &&
                        !(cell->action == 4 && (cell->heights >> 8) == 3 &&
                          vertex->position.vy == -1000))
                        vertex->position.pad = 1;
                    else
                        vertex->position.pad = 2;
                }
                continue;
            }
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++, vertex++) {
                found = 0;
                if (x != 0) {
                    neighbor = &TrialMapLayout[row + z][column + x - 1];
                    other = tiles[z * 8 + x - 1];
                    for (j = 0; j < (int)TrialTerrainSourceModels[neighbor->terrain]->header->parts[0].vertex_count;
                         j++, other++) {
                        if (*(int *)&vertex->position == *(int *)&other->position &&
                            vertex->position.vz == other->position.vz) {
                            if (other->shared)
                                vertex->shared = other->shared;
                            else {
                                vertex->shared = other;
                                other->position.pad = 2;
                            }
                            found = 1;
                            break;
                        }
                    }
                }
                if (z != 0) {
                    neighbor = &TrialMapLayout[row + z - 1][column + x];
                    other = tiles[(z - 1) * 8 + x];
                    for (j = 0; j < (int)TrialTerrainSourceModels[neighbor->terrain]->header->parts[0].vertex_count;
                         j++, other++) {
                        if (*(int *)&vertex->position == *(int *)&other->position &&
                            vertex->position.vz == other->position.vz) {
                            if (other->shared)
                                vertex->shared = other->shared;
                            else {
                                vertex->shared = other;
                                other->position.pad = 2;
                            }
                            found = 1;
                            break;
                        }
                    }
                }
                if (!found) {
                    if (((vertex->position.vy == 1000 && (cell->heights & 255) != 1) ||
                         (vertex->position.vy == 3000 && (cell->heights & 255) != 3) ||
                         (vertex->position.vy == -1000 && (cell->heights >> 8) != 1) ||
                         (vertex->position.vy == -3000 && (cell->heights >> 8) != 3)) &&
                        !(x == 0 && vertex->position.vx == bounds.min_x) &&
                        !(x == 7 && vertex->position.vx == bounds.max_x) &&
                        !(z == 0 && vertex->position.vz == bounds.max_z) &&
                        !(z == 7 && vertex->position.vz == bounds.min_z) &&
                        !(cell->action == 2 &&
                          (((cell->heights >> 8) == 2 && vertex->position.vy == -1000) ||
                           ((cell->heights >> 8) == 4 && vertex->position.vy == -3000))) &&
                        !(cell->action == 4 && (cell->heights >> 8) == 3 &&
                          vertex->position.vy == -1000))
                        vertex->position.pad = 1;
                    else
                        vertex->position.pad = 2;
                }
            }
        }
    }

    vertex_count = 0;
    output_vertex = (SVECTOR *)(header + 1);
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[row + z][column];
        for (x = 0; x < 8; x++, cell++) {
            vertex = tiles[z * 8 + x];
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++, vertex++) {
                if (vertex->position.pad == 2) {
                    vertex->position.pad = vertex_count++;
                    *scratch_vertex = vertex->position;
                    *output_vertex++ = *scratch_vertex;
                }
            }
        }
    }
    TrialTerrainMergeFaces = 1;
    remainder = vertex_count % 3;
    if (remainder)
        vertex_count += 3 - remainder;
    output_face = (ModelFace *)((SVECTOR *)(header + 1) + vertex_count);
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[row + z][column];
        for (x = 0; x < 8; x++, cell++) {
            vertex = tiles[z * 8 + x];
            for (i = 0; i < TrialTerrainSourceModels[cell->terrain]->header->face_count; i++)
                faces[i] = TrialTerrainSourceModels[cell->terrain]->header->faces[i];
            PrepareTrialTerrainFaces(faces, column + x, row + z,
                TrialTerrainSourceModels[cell->terrain]->header->face_count, 0);
            for (i = 0; i < TrialTerrainSourceModels[cell->terrain]->header->face_count; i++) {
                *scratch_face = faces[i];
                if (scratch_face->vertex_offset[0] || scratch_face->vertex_offset[1] ||
                    scratch_face->vertex_offset[2] || scratch_face->vertex_offset[3]) {
                    if (scratch_face->vertex_offset[3] != -1) {
                        for (j = 0; j < 4; j++) {
                            reference = &vertex[scratch_face->vertex_offset[j] >> 3];
                            if (reference->shared)
                                scratch_face->vertex_offset[j] = reference->shared->position.pad << 3;
                            else
                                scratch_face->vertex_offset[j] = reference->position.pad << 3;
                        }
                        *output_face++ = *scratch_face;
                        face_count++;
                    } else {
                        for (j = 0; j < 3; j++) {
                            reference = &vertex[scratch_face->vertex_offset[j] >> 3];
                            if (reference->shared)
                                scratch_face->vertex_offset[j] = reference->shared->position.pad << 3;
                            else
                                scratch_face->vertex_offset[j] = reference->position.pad << 3;
                        }
                        *output_face++ = *scratch_face;
                        face_count++;
                    }
                }
            }
        }
    }
    for (i = 0; i < 64; i++)
        vfree(tiles[i]);
    header = vmemoryGC(vrealloc(header, sizeof(ModelHeader) +
        vertex_count * sizeof(SVECTOR) + face_count * sizeof(ModelFace)));
    *header = TrialTerrainHeaderTemplate;
    header->vertex_count = vertex_count;
    header->face_count = face_count;
    header->faces = (ModelFace *)(sizeof(ModelHeader) + vertex_count * sizeof(SVECTOR));
    header->parts[0].vertex_count = vertex_count;
    header->parts[0].vertices = (SVECTOR *)sizeof(ModelHeader);
    return CreateModelInstance(header);
}
