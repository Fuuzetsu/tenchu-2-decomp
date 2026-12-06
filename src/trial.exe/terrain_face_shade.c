#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);

/* Each vertex selects a sample offset in the 33-by-33 corner cache, then
 * one of its eleven shade channels. Face levels map to channels through a
 * separate table; only the first shade byte of each face vertex is written. */
#define SAMPLE_SHADE(samples, bank, sample_offset, level) \
    (samples)[(sample_offset)].shade[TrialTerrainShadeChannels[(bank)][(level)]]

void ShadeTrialTerrainFace(TrialMapCell *cell, ModelFace *face,
                          TrialTerrainLightSamples *samples)
{
    short level_offsets[4];
    short bank, level, face_kind;

    memset(level_offsets, 0, sizeof(level_offsets));
    bank = (face->texture_page & TRIAL_TERRAIN_FACE_LOWER_BANK) != 0;
    level = (face->texture_page >> TRIAL_TERRAIN_FACE_LEVEL_SHIFT) & TRIAL_TERRAIN_FACE_LEVEL_MASK;
    face_kind = (face->texture_page >> TRIAL_TERRAIN_FACE_KIND_SHIFT) & TRIAL_TERRAIN_FACE_KIND_MASK;
    if (face_kind == TRIAL_TERRAIN_FACE_TOP || face_kind == TRIAL_TERRAIN_FACE_UNDERSIDE) {
        if (cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) {
            level_offsets[0] = level_offsets[1] = 0;
            level_offsets[2] = level_offsets[3] = -1;
        }
        /* The first rotation index is deliberately unmasked. */
        face->shade[0][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[TRIAL_TERRAIN_UPPER_BANK][face_kind]
                [cell->terrain_rotation],
            level + level_offsets[0]);
        face->shade[1][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[TRIAL_TERRAIN_UPPER_BANK][face_kind]
                [(cell->terrain_rotation + 1) & 3],
            level + level_offsets[1]);
        face->shade[2][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[TRIAL_TERRAIN_UPPER_BANK][face_kind]
                [(cell->terrain_rotation + 3) & 3],
            level + level_offsets[2]);
        face->shade[3][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[TRIAL_TERRAIN_UPPER_BANK][face_kind]
                [(cell->terrain_rotation + 2) & 3],
            level + level_offsets[3]);
    } else if (!bank) {
        if ((cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) &&
            (face_kind == TRIAL_TERRAIN_FACE_EAST ||
             face_kind == TRIAL_TERRAIN_FACE_WEST) &&
            (cell->heights >> 8) == level) {
            short slope_set = face_kind != TRIAL_TERRAIN_FACE_EAST;
            /* This slope writes three vertices; the fourth shade is retained. */
            face->shade[0][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainSlopeSampleOffsets[slope_set]
                    [(face_kind + cell->terrain_rotation) & 3][0],
                level);
            face->shade[1][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainSlopeSampleOffsets[slope_set]
                    [(face_kind + cell->terrain_rotation) & 3][1],
                level - 1);
            face->shade[2][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainSlopeSampleOffsets[slope_set]
                    [(face_kind + cell->terrain_rotation) & 3][2],
                level - 1);
        } else {
            face->shade[0][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][0],
                level);
            face->shade[1][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][1],
                level);
            face->shade[2][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][2],
                level - 1);
            face->shade[3][0] = SAMPLE_SHADE(samples, bank,
                TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][3],
                level - 1);
        }
    } else {
        if (cell->action & TRIAL_TERRAIN_PIT)
            level_offsets[0] = level_offsets[1] = 2;
        else
            level_offsets[0] = level_offsets[1] = 1;
        face->shade[0][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][0],
            level - level_offsets[0]);
        face->shade[1][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][1],
            level - level_offsets[1]);
        face->shade[2][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][2],
            level);
        face->shade[3][0] = SAMPLE_SHADE(samples, bank,
            TrialTerrainFaceSampleOffsets[bank][(face_kind + cell->terrain_rotation) & 3][3],
            level);
    }
}

#undef SAMPLE_SHADE
