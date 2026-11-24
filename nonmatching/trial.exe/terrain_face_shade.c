#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);

/* Each corner selects one of eleven height samples in the 33-by-33 cache. */
#define Shade(corner, height) \
    samples[(corner)].shade[TrialTerrainShadeLevels[layer][(height)]]

void ShadeTrialTerrainFace(TrialMapCell *cell, ModelFace *face,
                          TrialTerrainLightSamples *samples)
{
    short offsets[4];
    int layer, height, kind;

    memset(offsets, 0, sizeof(offsets));
    layer = (face->texture_page & 0x8000) != 0;
    height = (face->texture_page >> 12) & 7;
    kind = (face->texture_page >> 9) & 7;
    if (kind == 4 || kind == 5) {
        if (cell->action & 2) {
            offsets[0] = offsets[1] = 0;
            offsets[2] = offsets[3] = -1;
        }
        face->shade[0][0] = Shade(
            TrialTerrainShadeCorners[kind][cell->terrain_rotation],
            height + offsets[0]);
        face->shade[1][0] = Shade(
            TrialTerrainShadeCorners[kind][(cell->terrain_rotation + 1) & 3],
            height + offsets[1]);
        face->shade[2][0] = Shade(
            TrialTerrainShadeCorners[kind][(cell->terrain_rotation + 3) & 3],
            height + offsets[2]);
        face->shade[3][0] = Shade(
            TrialTerrainShadeCorners[kind][(cell->terrain_rotation + 2) & 3],
            height + offsets[3]);
    } else if (!layer) {
        if ((cell->action & 2) && (kind == 1 || kind == 3) &&
            (cell->heights >> 8) == height) {
            face->shade[0][0] = Shade(
                TrialTerrainSlopeShadeCorners[kind != 1][(kind + cell->terrain_rotation) & 3][0],
                height);
            face->shade[1][0] = Shade(
                TrialTerrainSlopeShadeCorners[kind != 1][(kind + cell->terrain_rotation) & 3][1],
                height - 1);
            face->shade[2][0] = Shade(
                TrialTerrainSlopeShadeCorners[kind != 1][(kind + cell->terrain_rotation) & 3][2],
                height - 1);
        } else {
            face->shade[0][0] = Shade(
                TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][0],
                height);
            face->shade[1][0] = Shade(
                TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][1],
                height);
            face->shade[2][0] = Shade(
                TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][2],
                height - 1);
            face->shade[3][0] = Shade(
                TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][3],
                height - 1);
        }
    } else {
        offsets[0] = offsets[1] = (cell->action & 0x40) ? 2 : 1;
        face->shade[0][0] = Shade(
            TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][0],
            height - offsets[0]);
        face->shade[1][0] = Shade(
            TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][1],
            height - offsets[1]);
        face->shade[2][0] = Shade(
            TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][2],
            height);
        face->shade[3][0] = Shade(
            TrialTerrainShadeCorners[layer * 6 + ((kind + cell->terrain_rotation) & 3)][3],
            height);
    }
}

#undef Shade
