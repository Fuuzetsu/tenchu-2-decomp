#include "trial_map.h"
#include "memory.h"

void *memset(void *destination, int value, unsigned int size);

typedef struct TrialTerrainVertex {
    SVECTOR position; /* Source pad, then a keep flag or packed index. */
    struct TrialTerrainVertex *shared;
} TrialTerrainVertex;

/* The code still differs in stack offsets: retail reserves sixteen more bytes
 * between tiles and bounds. Keep this outside matching coverage until the
 * original local-storage layout is recovered. */
ModelInstance *BuildTrialTerrainChunk(short column, short row)
{
    ModelFace faces[44];
    TrialTerrainVertex *tiles[64], *vertex, *other;
    TrialMapCell *cell, *neighbor;
    SVECTOR *scratch_vertex = (SVECTOR *)0x1f800000;
    ModelFace *scratch_face = (ModelFace *)0x1f800008;
    TrialTerrainBounds bounds = TrialTerrainChunkBounds;
    SVECTOR *output_vertex;
    ModelFace *output_face;
    int x, z, i, j, size;
    short corner;
    short vertex_capacity = 0, face_capacity = 0;
    short vertex_count, face_count = 0, remainder, found;
    ModelHeader *header;

    /* Rotate the four X/Z corners, keeping each source height and pad word. */
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < 8; x++) {
            vertex_capacity += TrialTerrainSourceModels[cell->terrain]->header->vertex_count;
            face_capacity += TrialTerrainSourceModels[cell->terrain]->header->face_count;
            size = TrialTerrainSourceModels[cell->terrain]->header->vertex_count *
                sizeof(TrialTerrainVertex);
            vertex = valloc(size);
            tiles[z * 8 + x] = vertex;
            memset(vertex, 0, size);
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++) {
                *scratch_vertex = TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertices[i];
                {
                    short corner_x[4] = {-1000, 1000, 1000, -1000};
                    short corner_z[4] = {1000, 1000, -1000, -1000};
                    if (scratch_vertex->vx < 0) {
                        if (scratch_vertex->vz > 0)
                            corner = 0;
                        else
                            corner = 3;
                    } else {
                        if (scratch_vertex->vz > 0)
                            corner = 1;
                        else
                            corner = 2;
                    }
                    /* Rotation is bits 8..15 of the cell's first packed word. */
                    scratch_vertex->vx = corner_x[(corner + ((*(unsigned int *)cell >> 8) & 255)) & 3];
                    scratch_vertex->vz = corner_z[(corner + ((*(unsigned int *)cell >> 8) & 255)) & 3];
                    scratch_vertex->vx += x * 2000 - 7000;
                    scratch_vertex->vz += 7000 - z * 2000;
                }
                vertex->position = *scratch_vertex;
                vertex++;
            }
            cell++;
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
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < 8; x++) {
            if (x == 0 && z == 0) {
                vertex = tiles[z * 8 + x];
                /* Seed the first tile before either sharing direction exists.
                 * Keep geometry rejection separate from the two slope cases. */
                for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                     i++) {
                    if (!(((vertex->position.vy == 1000 && (cell->heights & 255) != 1) ||
                         (vertex->position.vy == 3000 && (cell->heights & 255) != 3) ||
                         (vertex->position.vy == -1000 && (cell->heights >> 8) != 1) ||
                         (vertex->position.vy == -3000 && (cell->heights >> 8) != 3)) &&
                        vertex->position.vx != bounds.min_x &&
                        vertex->position.vz != bounds.max_z))
                        vertex->position.pad = 2;
                    else if (cell->action == 2 &&
                             (((cell->heights >> 8) == 2 && vertex->position.vy == -1000) ||
                              ((cell->heights >> 8) == 4 && vertex->position.vy == -3000)))
                        vertex->position.pad = 2;
                    else if (!(cell->action == 4 && (cell->heights >> 8) == 3 &&
                               vertex->position.vy == -1000))
                        vertex->position.pad = 1;
                    else
                        vertex->position.pad = 2;
                    vertex++;
                }
            } else {
                vertex = tiles[z * 8 + x];
                for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                     i++) {
                    found = 0;
                    if (x != 0) {
                        int left_column = column - 1;
                        neighbor = &TrialMapLayout[z + row][x + left_column];
                        other = tiles[z * 8 + x - 1];
                        for (j = 0; j < (int)TrialTerrainSourceModels[neighbor->terrain]->header->parts[0].vertex_count;
                             j++) {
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
                            other++;
                        }
                    }
                    if (z != 0) {
                        int above_row = row - 1;
                        neighbor = &TrialMapLayout[z + above_row][x + column];
                        other = tiles[(z - 1) * 8 + x];
                        for (j = 0; j < (int)TrialTerrainSourceModels[neighbor->terrain]->header->parts[0].vertex_count;
                             j++) {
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
                            other++;
                        }
                    }
                    if (!found) {
                        if (!(((vertex->position.vy == 1000 && (cell->heights & 255) != 1) ||
                             (vertex->position.vy == 3000 && (cell->heights & 255) != 3) ||
                             (vertex->position.vy == -1000 && (cell->heights >> 8) != 1) ||
                             (vertex->position.vy == -3000 && (cell->heights >> 8) != 3)) &&
                            !(x == 0 && vertex->position.vx == bounds.min_x) &&
                            !(x == 7 && vertex->position.vx == bounds.max_x) &&
                            !(z == 0 && vertex->position.vz == bounds.max_z) &&
                            !(z == 7 && vertex->position.vz == bounds.min_z)))
                            vertex->position.pad = 2;
                        else if (cell->action == 2 &&
                                 (((cell->heights >> 8) == 2 && vertex->position.vy == -1000) ||
                                  ((cell->heights >> 8) == 4 && vertex->position.vy == -3000)))
                            vertex->position.pad = 2;
                        else if (!(cell->action == 4 && (cell->heights >> 8) == 3 &&
                                   vertex->position.vy == -1000))
                            vertex->position.pad = 1;
                        else
                            vertex->position.pad = 2;
                    }
                    vertex++;
                }
            }
            cell++;
        }
    }

    vertex_count = 0;
    output_vertex = (SVECTOR *)(header + 1);
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < 8; x++) {
            vertex = tiles[z * 8 + x];
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++) {
                if (vertex->position.pad == 2) {
                    vertex->position.pad = vertex_count;
                    vertex_count++;
                    *scratch_vertex = vertex->position;
                    *output_vertex++ = *scratch_vertex;
                }
                vertex++;
            }
            cell++;
        }
    }
    TrialTerrainMergeFaces = 1;
    remainder = vertex_count % 3;
    if (remainder)
        vertex_count += 3 - remainder;
    output_face = (ModelFace *)((SVECTOR *)(header + 1) + vertex_count);
    for (z = 0; z < 8; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < 8; x++) {
            vertex = tiles[z * 8 + x];
            for (i = 0; i < TrialTerrainSourceModels[cell->terrain]->header->face_count; i++)
                faces[i] = TrialTerrainSourceModels[cell->terrain]->header->faces[i];
            PrepareTrialTerrainFaces(faces, column + x, z + row,
                TrialTerrainSourceModels[cell->terrain]->header->face_count, 0);
            for (i = 0; i < TrialTerrainSourceModels[cell->terrain]->header->face_count; i++) {
                *scratch_face = faces[i];
                if (scratch_face->vertex_offset[0] || scratch_face->vertex_offset[1] ||
                    scratch_face->vertex_offset[2] || scratch_face->vertex_offset[3]) {
                    if (scratch_face->vertex_offset[3] != -1) {
                        for (j = 0; j < 4; j++) {
                            int vertex_index = scratch_face->vertex_offset[j] >> 3;
                            if (vertex[vertex_index].shared)
                                scratch_face->vertex_offset[j] = vertex[vertex_index].shared->position.pad << 3;
                            else
                                scratch_face->vertex_offset[j] = vertex[vertex_index].position.pad << 3;
                        }
                        *output_face++ = *scratch_face;
                        face_count++;
                    } else {
                        for (j = 0; j < 3; j++) {
                            int vertex_index = scratch_face->vertex_offset[j] >> 3;
                            if (vertex[vertex_index].shared)
                                scratch_face->vertex_offset[j] = vertex[vertex_index].shared->position.pad << 3;
                            else
                                scratch_face->vertex_offset[j] = vertex[vertex_index].position.pad << 3;
                        }
                        *output_face++ = *scratch_face;
                        face_count++;
                    }
                }
            }
            cell++;
        }
    }
    for (x = 0; x < 64; x++)
        vfree(tiles[x]);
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
