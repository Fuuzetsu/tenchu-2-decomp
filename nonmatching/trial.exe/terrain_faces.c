#include "trial_map.h"
#include "model_draw.h"
#include "actor_control.h"

/* Neighbors cover a side only up to the lower of their two height bands.
 * Opposing slopes need separate adjustments on each cardinal side. */
void PrepareTrialTerrainFaces(ModelFace *faces, short column, short row,
                             short count, short mode)
{
    TrialMapCell *cell = &TrialMapLayout[row][column];
    TrialMapCell *neighbor;
    TrialTerrainLightSamples *samples =
        &TrialTerrainWorkspace[row * 33 + column];
    short limit[2][4], height[2], adjacent[2], adjustment[2];
    int sides = 0, slope, i, bank, kind, level, direction;
    ModelFace *face, *other;

    slope = cell->action & 2 ? 1 : (cell->action >> 1) & 2;
    if (row != 0) {
        adjustment[0] = slope && cell->terrain_rotation != 0 ? -slope : 0;
        neighbor = &TrialMapLayout[row - 1][column];
        if ((neighbor->action & 2) && neighbor->terrain_rotation != 2)
            adjustment[1] = -1;
        else if ((neighbor->action & 4) && neighbor->terrain_rotation != 2)
            adjustment[1] = -2;
        else
            adjustment[1] = 0;
        if (adjustment[0] && adjustment[1] &&
            (cell->heights >> 8) == (neighbor->heights >> 8) &&
            (cell->terrain_rotation & 1) && (neighbor->terrain_rotation & 1) &&
            cell->action == neighbor->action &&
            cell->terrain_rotation == neighbor->terrain_rotation)
            adjustment[0] = adjustment[1] = 0;
        if (((cell->heights >> 8) + adjustment[0] &&
             (neighbor->heights >> 8) + adjustment[1]) ||
            ((cell->heights & 255) && (neighbor->heights & 255))) {
            height[0] = (cell->heights >> 8) + adjustment[0];
            height[1] = cell->heights & 255;
            adjacent[0] = (neighbor->heights >> 8) + adjustment[1];
            adjacent[1] = neighbor->heights & 255;
            for (i = 0; i < 2; i++)
                limit[i][0] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            sides |= 1;
        }
    }
    if (row != 31) {
        adjustment[0] = slope && cell->terrain_rotation != 2 ? -slope : 0;
        neighbor = &TrialMapLayout[row + 1][column];
        if ((neighbor->action & 2) && neighbor->terrain_rotation != 0)
            adjustment[1] = -1;
        else if ((neighbor->action & 4) && neighbor->terrain_rotation != 0)
            adjustment[1] = -2;
        else
            adjustment[1] = 0;
        if (adjustment[0] && adjustment[1] &&
            (cell->heights >> 8) == (neighbor->heights >> 8) &&
            (cell->terrain_rotation & 1) && (neighbor->terrain_rotation & 1) &&
            cell->action == neighbor->action &&
            cell->terrain_rotation == neighbor->terrain_rotation)
            adjustment[0] = adjustment[1] = 0;
        if (((cell->heights >> 8) + adjustment[0] &&
             (neighbor->heights >> 8) + adjustment[1]) ||
            ((cell->heights & 255) && (neighbor->heights & 255))) {
            height[0] = (cell->heights >> 8) + adjustment[0];
            height[1] = cell->heights & 255;
            adjacent[0] = (neighbor->heights >> 8) + adjustment[1];
            adjacent[1] = neighbor->heights & 255;
            for (i = 0; i < 2; i++)
                limit[i][2] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            sides |= 4;
        }
    }
    if (column != 0) {
        adjustment[0] = slope && cell->terrain_rotation != 3 ? -slope : 0;
        neighbor = &TrialMapLayout[row][column - 1];
        if ((neighbor->action & 2) && neighbor->terrain_rotation != 1)
            adjustment[1] = -1;
        else if ((neighbor->action & 4) && neighbor->terrain_rotation != 1)
            adjustment[1] = -2;
        else
            adjustment[1] = 0;
        if (adjustment[0] && adjustment[1] &&
            (cell->heights >> 8) == (neighbor->heights >> 8) &&
            !(cell->terrain_rotation & 1) && !(neighbor->terrain_rotation & 1) &&
            cell->action == neighbor->action &&
            cell->terrain_rotation == neighbor->terrain_rotation)
            adjustment[0] = adjustment[1] = 0;
        if (((cell->heights >> 8) + adjustment[0] &&
             (neighbor->heights >> 8) + adjustment[1]) ||
            ((cell->heights & 255) && (neighbor->heights & 255))) {
            height[0] = (cell->heights >> 8) + adjustment[0];
            height[1] = cell->heights & 255;
            adjacent[0] = (neighbor->heights >> 8) + adjustment[1];
            adjacent[1] = neighbor->heights & 255;
            for (i = 0; i < 2; i++)
                limit[i][3] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            sides |= 8;
        }
    }
    if (column != 31) {
        adjustment[0] = slope && cell->terrain_rotation != 1 ? -slope : 0;
        neighbor = &TrialMapLayout[row][column + 1];
        if ((neighbor->action & 2) && neighbor->terrain_rotation != 3)
            adjustment[1] = -1;
        else if ((neighbor->action & 4) && neighbor->terrain_rotation != 3)
            adjustment[1] = -2;
        else
            adjustment[1] = 0;
        if (adjustment[0] && adjustment[1] &&
            (cell->heights >> 8) == (neighbor->heights >> 8) &&
            !(cell->terrain_rotation & 1) && !(neighbor->terrain_rotation & 1) &&
            cell->action == neighbor->action &&
            cell->terrain_rotation == neighbor->terrain_rotation)
            adjustment[0] = adjustment[1] = 0;
        if (((cell->heights >> 8) + adjustment[0] &&
             (neighbor->heights >> 8) + adjustment[1]) ||
            ((cell->heights & 255) && (neighbor->heights & 255))) {
            height[0] = (cell->heights >> 8) + adjustment[0];
            height[1] = cell->heights & 255;
            adjacent[0] = (neighbor->heights >> 8) + adjustment[1];
            adjacent[1] = neighbor->heights & 255;
            for (i = 0; i < 2; i++)
                limit[i][1] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            sides |= 2;
        }
    }

    if (mode && !(cell->action & 0x4f8))
        ModelDrawMode = 6;
    else if (cell->action & 8)
        ModelDrawMode = 0;
    else
        ModelDrawMode = 3;
    for (i = 0; i < count; i++)
        ShadeTrialTerrainFace(cell, &faces[i], samples);

    for (i = 0, face = faces; i < count; i++, face++) {
        bank = (unsigned short)face->texture_page >> 15;
        kind = (face->texture_page >> 9) & 7;
        level = (face->texture_page >> 12) & 7;
        if (level == 0 && kind == 4 &&
            (cell->action == 8 || cell->action == 128) && ((GameTick >> 5) & 1)) {
            face->uv[0][0] += 63;
            face->uv[1][0] -= 63;
            face->uv[2][0] += 63;
            face->uv[3][0] -= 63;
        }
        if (mode) {
            if ((!bank && !(cell->action & 1) && !level) ||
                (mode == 2 && !bank && level)) {
                face->vertex_offset[3] = face->vertex_offset[2] =
                    face->vertex_offset[1] = face->vertex_offset[0] = 0;
            }
        } else {
            face->texture_page &= 0xff9f;
        }
        if (kind >= 4)
            continue;
        direction = (kind + cell->terrain_rotation) & 3;
        if (((sides & 1) && direction == 0 && limit[bank][0] >= level) ||
            ((sides & 2) && direction == 1 && limit[bank][1] >= level) ||
            ((sides & 4) && direction == 2 && limit[bank][2] >= level) ||
            ((sides & 8) && direction == 3 && limit[bank][3] >= level) ||
            (bank && ((column == 0 && direction == 3) ||
                      (column == 31 && direction == 1) ||
                      (row == 0 && direction == 0) ||
                      (row == 31 && direction == 2)))) {
            face->vertex_offset[3] = face->vertex_offset[2] =
                face->vertex_offset[1] = face->vertex_offset[0] = 0;
            continue;
        }
        if (!TrialTerrainMergeFaces)
            continue;
        kind = (face->texture_page >> 9) & 7;
        if (!bank) {
            if ((level != 1 && level != 3) || (cell->heights >> 8) == level)
                continue;
            if (cell->action == 4 && ((cell->heights >> 8) != 4 || level != 1))
                continue;
            if (cell->action == 2 && level == (cell->heights >> 8) - 1) {
                if (kind == 2)
                    continue;
                other = face - 3;
                if (kind == 0) {
                    other->shade[2][0] = face->shade[2][0];
                    other->shade[3][0] = face->shade[3][0];
                    other->vertex_offset[2] = face->vertex_offset[2];
                    other->vertex_offset[3] = face->vertex_offset[3];
                    other->uv[2][1] = face->uv[2][1];
                    other->uv[3][1] = face->uv[3][1];
                    face->vertex_offset[3] = face->vertex_offset[2] =
                        face->vertex_offset[1] = face->vertex_offset[0] = 0;
                    continue;
                }
                if (kind == 1) {
                    face->shade[1][0] = other->shade[0][0];
                    face->uv[1][1] -= 32;
                    face->vertex_offset[1] = other->vertex_offset[0];
                } else if (kind == 3) {
                    other = face - 4;
                    face->shade[0][0] = other->shade[0][0];
                    face->uv[0][1] -= 32;
                    face->vertex_offset[0] = other->vertex_offset[0];
                } else {
                    continue;
                }
                other->vertex_offset[3] = other->vertex_offset[2] =
                    other->vertex_offset[1] = other->vertex_offset[0] = 0;
            } else {
                other = face - 4;
                other->shade[2][0] = face->shade[2][0];
                other->shade[3][0] = face->shade[3][0];
                other->vertex_offset[2] = face->vertex_offset[2];
                other->vertex_offset[3] = face->vertex_offset[3];
                other->uv[3][1] += 32;
                other->uv[2][1] += 32;
                face->vertex_offset[3] = face->vertex_offset[2] =
                    face->vertex_offset[1] = face->vertex_offset[0] = 0;
            }
        } else if ((level & 1) && (cell->heights & 255) != level &&
                   cell->action != 0x40) {
            other = face + 4;
            face->shade[2][0] = other->shade[2][0];
            face->shade[3][0] = other->shade[3][0];
            face->vertex_offset[2] = other->vertex_offset[2];
            face->vertex_offset[3] = other->vertex_offset[3];
            face->uv[3][1] += 32;
            face->uv[2][1] += 32;
            other->vertex_offset[3] = other->vertex_offset[2] =
                other->vertex_offset[1] = other->vertex_offset[0] = 0;
        }
    }
}
