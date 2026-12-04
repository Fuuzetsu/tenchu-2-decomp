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
    TrialTerrainLightSamples *samples;
    /* Original occupancy writes cover three sides; the array is never read. */
    short limit[2][4], present[2][4], height[2], adjacent[2], adjustment[2];
    int sides = 0, slope, i;
    short bank;
    short kind;
    short level;
    short direction;
    ModelFace *base_faces = faces, *other;

    if (cell->action & 2)
        slope = 1;
    else
        slope = (cell->action >> 1) & 2;
    samples = &TrialTerrainWorkspace[column + row * 33];
    if (row != 0) {
        if (slope && cell->terrain_rotation != 0)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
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
            for (i = 0; i < 2; i++) {
                present[i][0] = height[i] != 0;
                limit[i][0] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            }
            sides |= 1;
        }
    }
    if (row != 31) {
        if (slope && cell->terrain_rotation != 2)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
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
            for (i = 0; i < 2; i++) {
                present[i][2] = height[i] != 0;
                limit[i][2] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            }
            sides |= 4;
        }
    }
    if (column != 0) {
        if (slope && cell->terrain_rotation != 3)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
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
            for (i = 0; i < 2; i++) {
                present[i][3] = height[i] != 0;
                limit[i][3] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            }
            sides |= 8;
        }
    }
    if (column != 31) {
        if (slope && cell->terrain_rotation != 1)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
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
            /* The east side omits the occupancy writes. */
            for (i = 0; i < 2; i++) {
                limit[i][1] = height[i] < adjacent[i] ? height[i] : adjacent[i];
            }
            sides |= 2;
        }
    }

    if (mode && !(cell->action & 0x4f8))
        ModelDrawMode = MODEL_DRAW_WIREFRAME;
    else if (cell->action & 8)
        ModelDrawMode = MODEL_DRAW_TEXTURED;
    else
        ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
    for (i = 0; i < count; i++)
        ShadeTrialTerrainFace(cell, &faces[i], samples);

    for (i = 0; i < count; i++, faces++) {
        bank = (faces->texture_page >> 15) & 1;
        kind = (faces->texture_page >> 9) & 7;
        level = (faces->texture_page >> 12) & 7;
        if (level == 0 && kind == 4 &&
            (cell->action == 8 || cell->action == 128) && ((GameTick >> 5) & 1)) {
            faces->uv[0][0] += 63;
            faces->uv[1][0] -= 63;
            faces->uv[2][0] += 63;
            faces->uv[3][0] -= 63;
        }
        if (mode) {
            if ((!bank && !(cell->action & 1) && !level) ||
                (mode == 2 && !bank && level)) {
                faces->vertex_offset[0] = faces->vertex_offset[1] =
                    faces->vertex_offset[2] = faces->vertex_offset[3] = 0;
            }
        } else {
            faces->texture_page &= 0xff9f;
        }
        if (kind >= 4)
            continue;
        direction = (kind + cell->terrain_rotation) & 3;
        if (((sides & 1) && direction == 0 && limit[bank][0] >= level) ||
            ((sides & 2) && direction == 1 && limit[bank][1] >= level) ||
            ((sides & 4) && direction == 2 && limit[bank][2] >= level) ||
            ((sides & 8) && direction == 3 && limit[bank][3] >= level) ||
            (((column == 0 && direction == 3) ||
              (column == 31 && direction == 1) ||
              (row == 0 && direction == 0) ||
              (row == 31 && direction == 2)) && bank)) {
            faces->vertex_offset[0] = faces->vertex_offset[1] =
                faces->vertex_offset[2] = faces->vertex_offset[3] = 0;
            continue;
        }
        if (!TrialTerrainMergeFaces)
            continue;
        kind = (faces->texture_page >> 9) & 7;
        if (!bank && (level == 1 || level == 3) &&
            (cell->heights >> 8) != level) {
            if (cell->action == 4 && ((cell->heights >> 8) != 4 || level != 1))
                continue;
            if (cell->action == 2 && level == (cell->heights >> 8) - 1) {
                if (kind == 2)
                    continue;
                if (kind == 0) {
                    other = &base_faces[i - 3];
                    other->shade[2][0] = faces->shade[2][0];
                    other->shade[3][0] = faces->shade[3][0];
                    other->vertex_offset[2] = faces->vertex_offset[2];
                    other->vertex_offset[3] = faces->vertex_offset[3];
                    other->uv[2][1] = faces->uv[2][1];
                    other->uv[3][1] = faces->uv[3][1];
                    faces->vertex_offset[0] = faces->vertex_offset[1] =
                        faces->vertex_offset[2] = faces->vertex_offset[3] = 0;
                    continue;
                }
                if (kind == 1) {
                    other = &base_faces[i - 3];
                    faces->shade[1][0] = other->shade[0][0];
                    faces->vertex_offset[1] = other->vertex_offset[0];
                    faces->uv[1][1] -= 32;
                } else if (kind == 3) {
                    other = (ModelFace *)((unsigned char *)base_faces +
                                          (i - 4) * (int)sizeof(ModelFace));
                    faces->shade[0][0] = other->shade[0][0];
                    faces->vertex_offset[0] = other->vertex_offset[0];
                    faces->uv[0][1] -= 32;
                } else {
                    continue;
                }
                other->vertex_offset[0] = other->vertex_offset[1] =
                    other->vertex_offset[2] = other->vertex_offset[3] = 0;
            } else {
                other = &base_faces[i - 4];
                other->shade[2][0] = faces->shade[2][0];
                other->shade[3][0] = faces->shade[3][0];
                other->vertex_offset[2] = faces->vertex_offset[2];
                other->vertex_offset[3] = faces->vertex_offset[3];
                other->uv[2][1] += 32;
                other->uv[3][1] += 32;
                faces->vertex_offset[0] = faces->vertex_offset[1] =
                    faces->vertex_offset[2] = faces->vertex_offset[3] = 0;
            }
        } else if (bank && (level & 1) && (cell->heights & 255) != level &&
                   cell->action != 0x40) {
            int face_offset = i * sizeof(ModelFace);

            face_offset += 4 * sizeof(ModelFace);
            other = (ModelFace *)((unsigned char *)base_faces + face_offset);
            faces->shade[2][0] = other->shade[2][0];
            faces->shade[3][0] = other->shade[3][0];
            faces->vertex_offset[2] = other->vertex_offset[2];
            faces->vertex_offset[3] = other->vertex_offset[3];
            faces->uv[2][1] += 32;
            faces->uv[3][1] += 32;
            other->vertex_offset[0] = other->vertex_offset[1] =
                other->vertex_offset[2] = other->vertex_offset[3] = 0;
        }
    }
}
