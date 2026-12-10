#include "trial_map.h"
#include "memory.h"

void *memset(void *destination, int value, unsigned int size);

typedef struct TrialTerrainVertex {
    SVECTOR position; /* Source pad, then a keep flag or packed index. */
    struct TrialTerrainVertex *shared;
} TrialTerrainVertex;

typedef struct TrialTerrainChunkScratch {
    SVECTOR vertex;
    ModelFace face;
} TrialTerrainChunkScratch;

/* Before compaction, unshared vertices carry these decisions in position.pad.
 * Kept vertices replace the marker with their packed output index. */
enum { TERRAIN_VERTEX_DROP = 1, TERRAIN_VERTEX_KEEP = 2 };

ModelInstance *BuildTrialTerrainChunk(short column, short row)
{
    ModelFace faces[TRIAL_TERRAIN_FACE_CAPACITY];
    TrialTerrainVertex *tiles[TRIAL_TERRAIN_CHUNK_SIZE * TRIAL_TERRAIN_CHUNK_SIZE];
    TrialTerrainVertex *vertex, *other;
    TrialMapCell *cell, *neighbor;
    TrialTerrainChunkScratch *scratch = (TrialTerrainChunkScratch *)0x1f800000;
    SVECTOR *scratch_vertex = &scratch->vertex;
    ModelFace *scratch_face = &scratch->face;
    /* Unaccessed retail storage at SP+0x5e8..0x5f7, between tiles and
     * bounds. Its original type and purpose are unknown. */
    unsigned char unused_stack[16];
    TrialTerrainBounds bounds = TrialTerrainChunkBounds;
    SVECTOR *output_vertex;
    ModelFace *output_face;
    int x, z, i, j, size;
    short corner;
    short vertex_capacity = 0, face_capacity = 0;
    short vertex_count, face_count = 0, remainder, found;
    ModelHeader *header;

    /* Rotate the four X/Z corners, keeping each source height and pad word. */
    for (z = 0; z < TRIAL_TERRAIN_CHUNK_SIZE; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < TRIAL_TERRAIN_CHUNK_SIZE; x++) {
            vertex_capacity += TrialTerrainSourceModels[cell->terrain]->header->vertex_count;
            face_capacity += TrialTerrainSourceModels[cell->terrain]->header->face_count;
            size = TrialTerrainSourceModels[cell->terrain]->header->vertex_count *
                sizeof(TrialTerrainVertex);
            vertex = valloc(size);
            tiles[z * TRIAL_TERRAIN_CHUNK_SIZE + x] = vertex;
            memset(vertex, 0, size);
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++) {
                *scratch_vertex = TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertices[i];
                {
                    short corner_x[4] = {
                        -TRIAL_MAP_CELL_HALF_SIZE, TRIAL_MAP_CELL_HALF_SIZE,
                        TRIAL_MAP_CELL_HALF_SIZE, -TRIAL_MAP_CELL_HALF_SIZE
                    };
                    short corner_z[4] = {
                        TRIAL_MAP_CELL_HALF_SIZE, TRIAL_MAP_CELL_HALF_SIZE,
                        -TRIAL_MAP_CELL_HALF_SIZE, -TRIAL_MAP_CELL_HALF_SIZE
                    };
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
                    scratch_vertex->vx += x * TRIAL_MAP_CELL_SIZE - TRIAL_TERRAIN_CHUNK_CENTER_OFFSET;
                    scratch_vertex->vz += TRIAL_TERRAIN_CHUNK_CENTER_OFFSET - z * TRIAL_MAP_CELL_SIZE;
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
    for (z = 0; z < TRIAL_TERRAIN_CHUNK_SIZE; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < TRIAL_TERRAIN_CHUNK_SIZE; x++) {
            if (x == 0 && z == 0) {
                vertex = tiles[z * TRIAL_TERRAIN_CHUNK_SIZE + x];
                /* Seed the first tile before either sharing direction exists.
                 * Keep geometry rejection separate from the two slope cases. */
                for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                     i++) {
                    if (!(((vertex->position.vy == TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights & 255) != 1) ||
                         (vertex->position.vy == 3 * TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights & 255) != 3) ||
                         (vertex->position.vy == -TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights >> 8) != 1) ||
                         (vertex->position.vy == -3 * TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights >> 8) != 3)) &&
                        vertex->position.vx != bounds.min_x &&
                        vertex->position.vz != bounds.max_z))
                        vertex->position.pad = TERRAIN_VERTEX_KEEP;
                    else if (cell->action == TRIAL_TERRAIN_SLOPE_ONE_LEVEL &&
                             (((cell->heights >> 8) == 2 && vertex->position.vy == -TRIAL_TERRAIN_LEVEL_HEIGHT) ||
                              ((cell->heights >> 8) == 4 && vertex->position.vy == -3 * TRIAL_TERRAIN_LEVEL_HEIGHT)))
                        vertex->position.pad = TERRAIN_VERTEX_KEEP;
                    else if (!(cell->action == TRIAL_TERRAIN_SLOPE_TWO_LEVELS &&
                               (cell->heights >> 8) == 3 &&
                               vertex->position.vy == -TRIAL_TERRAIN_LEVEL_HEIGHT))
                        vertex->position.pad = TERRAIN_VERTEX_DROP;
                    else
                        vertex->position.pad = TERRAIN_VERTEX_KEEP;
                    vertex++;
                }
            } else {
                vertex = tiles[z * TRIAL_TERRAIN_CHUNK_SIZE + x];
                for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                     i++) {
                    found = 0;
                    if (x != 0) {
                        int left_column = column - 1;
                        neighbor = &TrialMapLayout[z + row][x + left_column];
                        other = tiles[z * TRIAL_TERRAIN_CHUNK_SIZE + x - 1];
                        for (j = 0; j < (int)TrialTerrainSourceModels[neighbor->terrain]->header->parts[0].vertex_count;
                             j++) {
                            if (*(int *)&vertex->position == *(int *)&other->position &&
                                vertex->position.vz == other->position.vz) {
                                if (other->shared)
                                    vertex->shared = other->shared;
                                else {
                                    vertex->shared = other;
                                    other->position.pad = TERRAIN_VERTEX_KEEP;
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
                        other = tiles[(z - 1) * TRIAL_TERRAIN_CHUNK_SIZE + x];
                        for (j = 0; j < (int)TrialTerrainSourceModels[neighbor->terrain]->header->parts[0].vertex_count;
                             j++) {
                            if (*(int *)&vertex->position == *(int *)&other->position &&
                                vertex->position.vz == other->position.vz) {
                                if (other->shared)
                                    vertex->shared = other->shared;
                                else {
                                    vertex->shared = other;
                                    other->position.pad = TERRAIN_VERTEX_KEEP;
                                }
                                found = 1;
                                break;
                            }
                            other++;
                        }
                    }
                    if (!found) {
                        if (!(((vertex->position.vy == TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights & 255) != 1) ||
                             (vertex->position.vy == 3 * TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights & 255) != 3) ||
                             (vertex->position.vy == -TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights >> 8) != 1) ||
                             (vertex->position.vy == -3 * TRIAL_TERRAIN_LEVEL_HEIGHT && (cell->heights >> 8) != 3)) &&
                            !(x == 0 && vertex->position.vx == bounds.min_x) &&
                            !(x == TRIAL_TERRAIN_CHUNK_SIZE - 1 && vertex->position.vx == bounds.max_x) &&
                            !(z == 0 && vertex->position.vz == bounds.max_z) &&
                            !(z == TRIAL_TERRAIN_CHUNK_SIZE - 1 && vertex->position.vz == bounds.min_z)))
                            vertex->position.pad = TERRAIN_VERTEX_KEEP;
                        else if (cell->action == TRIAL_TERRAIN_SLOPE_ONE_LEVEL &&
                                 (((cell->heights >> 8) == 2 && vertex->position.vy == -TRIAL_TERRAIN_LEVEL_HEIGHT) ||
                                  ((cell->heights >> 8) == 4 && vertex->position.vy == -3 * TRIAL_TERRAIN_LEVEL_HEIGHT)))
                            vertex->position.pad = TERRAIN_VERTEX_KEEP;
                        else if (!(cell->action == TRIAL_TERRAIN_SLOPE_TWO_LEVELS &&
                                   (cell->heights >> 8) == 3 &&
                                   vertex->position.vy == -TRIAL_TERRAIN_LEVEL_HEIGHT))
                            vertex->position.pad = TERRAIN_VERTEX_DROP;
                        else
                            vertex->position.pad = TERRAIN_VERTEX_KEEP;
                    }
                    vertex++;
                }
            }
            cell++;
        }
    }

    vertex_count = 0;
    output_vertex = (SVECTOR *)(header + 1);
    for (z = 0; z < TRIAL_TERRAIN_CHUNK_SIZE; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < TRIAL_TERRAIN_CHUNK_SIZE; x++) {
            vertex = tiles[z * TRIAL_TERRAIN_CHUNK_SIZE + x];
            for (i = 0; i < (int)TrialTerrainSourceModels[cell->terrain]->header->parts[0].vertex_count;
                 i++) {
                if (vertex->position.pad == TERRAIN_VERTEX_KEEP) {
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
    for (z = 0; z < TRIAL_TERRAIN_CHUNK_SIZE; z++) {
        cell = &TrialMapLayout[z + row][column];
        for (x = 0; x < TRIAL_TERRAIN_CHUNK_SIZE; x++) {
            vertex = tiles[z * TRIAL_TERRAIN_CHUNK_SIZE + x];
            for (i = 0; i < TrialTerrainSourceModels[cell->terrain]->header->face_count; i++)
                faces[i] = TrialTerrainSourceModels[cell->terrain]->header->faces[i];
            PrepareTrialTerrainFaces(faces, column + x, z + row,
                TrialTerrainSourceModels[cell->terrain]->header->face_count,
                TRIAL_TERRAIN_VIEW_NORMAL);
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
    for (x = 0; x < TRIAL_TERRAIN_CHUNK_SIZE * TRIAL_TERRAIN_CHUNK_SIZE; x++)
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
