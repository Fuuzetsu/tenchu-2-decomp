#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);

/* Each corner selects one of eleven height samples in the 33-by-33 cache.
 * Only the first shade byte of each vertex is written. */
#define SAMPLE_SHADE(corner, height_index) \
    samples[(corner)].shade[TrialTerrainShadeLevels[bank][(height_index)]]

void ShadeTrialTerrainFace(TrialMapCell *cell, ModelFace *face,
                          TrialTerrainLightSamples *samples)
{
    short height_offsets[4];
    short bank, height_index, face_kind;

    memset(height_offsets, 0, sizeof(height_offsets));
    bank = (face->texture_page & 0x8000) != 0;
    height_index = (face->texture_page >> 12) & 7;
    face_kind = (face->texture_page >> 9) & 7;
    if (face_kind == 4 || face_kind == 5) {
        if (cell->action & 2) {
            height_offsets[0] = height_offsets[1] = 0;
            height_offsets[2] = height_offsets[3] = -1;
        }
        /* The first rotation index is deliberately unmasked. */
        face->shade[0][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[0][face_kind][cell->terrain_rotation],
            height_index + height_offsets[0]);
        face->shade[1][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[0][face_kind][(cell->terrain_rotation + 1) & 3],
            height_index + height_offsets[1]);
        face->shade[2][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[0][face_kind][(cell->terrain_rotation + 3) & 3],
            height_index + height_offsets[2]);
        face->shade[3][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[0][face_kind][(cell->terrain_rotation + 2) & 3],
            height_index + height_offsets[3]);
    } else if (!bank) {
        if ((cell->action & 2) && (face_kind == 1 || face_kind == 3) &&
            (cell->heights >> 8) == height_index) {
            short slope_set = face_kind != 1;
            /* This slope writes three vertices; the fourth shade is retained. */
            face->shade[0][0] = SAMPLE_SHADE(
                TrialTerrainSlopeShadeCorners[slope_set]
                    [(face_kind + cell->terrain_rotation) & 3][0],
                height_index);
            face->shade[1][0] = SAMPLE_SHADE(
                TrialTerrainSlopeShadeCorners[slope_set]
                    [(face_kind + cell->terrain_rotation) & 3][1],
                height_index - 1);
            face->shade[2][0] = SAMPLE_SHADE(
                TrialTerrainSlopeShadeCorners[slope_set]
                    [(face_kind + cell->terrain_rotation) & 3][2],
                height_index - 1);
        } else {
            face->shade[0][0] = SAMPLE_SHADE(
                TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][0],
                height_index);
            face->shade[1][0] = SAMPLE_SHADE(
                TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][1],
                height_index);
            face->shade[2][0] = SAMPLE_SHADE(
                TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][2],
                height_index - 1);
            face->shade[3][0] = SAMPLE_SHADE(
                TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][3],
                height_index - 1);
        }
    } else {
        if (cell->action & 0x40)
            height_offsets[0] = height_offsets[1] = 2;
        else
            height_offsets[0] = height_offsets[1] = 1;
        face->shade[0][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][0],
            height_index - height_offsets[0]);
        face->shade[1][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][1],
            height_index - height_offsets[1]);
        face->shade[2][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][2],
            height_index);
        face->shade[3][0] = SAMPLE_SHADE(
            TrialTerrainShadeCorners[bank][(face_kind + cell->terrain_rotation) & 3][3],
            height_index);
    }
}

#undef SAMPLE_SHADE
