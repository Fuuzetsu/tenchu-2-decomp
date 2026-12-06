#include "trial_map.h"
#include "model_draw.h"
#include "actor_control.h"

/* Neighbors cover a side only up to the lower of their two height bands.
 * Opposing slopes need separate adjustments on each cardinal side. */
void PrepareTrialTerrainFaces(ModelFace *faces, short column, short row,
                             short count, short view)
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

    if (cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL)
        slope = 1;
    else
        slope = (cell->action >> 1) & 2;
    samples = &TrialTerrainLighting[column + row * TRIAL_TERRAIN_LIGHT_COLUMNS];
    if (row != 0) {
        if (slope && cell->terrain_rotation != 0)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
        neighbor = &TrialMapLayout[row - 1][column];
        if ((neighbor->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && neighbor->terrain_rotation != 2)
            adjustment[1] = -1;
        else if ((neighbor->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) && neighbor->terrain_rotation != 2)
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
    if (row != TRIAL_MAP_ROWS - 1) {
        if (slope && cell->terrain_rotation != 2)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
        neighbor = &TrialMapLayout[row + 1][column];
        if ((neighbor->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && neighbor->terrain_rotation != 0)
            adjustment[1] = -1;
        else if ((neighbor->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) && neighbor->terrain_rotation != 0)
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
        if ((neighbor->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && neighbor->terrain_rotation != 1)
            adjustment[1] = -1;
        else if ((neighbor->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) && neighbor->terrain_rotation != 1)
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
    if (column != TRIAL_MAP_COLUMNS - 1) {
        if (slope && cell->terrain_rotation != 1)
            adjustment[0] = -slope;
        else
            adjustment[0] = 0;
        neighbor = &TrialMapLayout[row][column + 1];
        if ((neighbor->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && neighbor->terrain_rotation != 3)
            adjustment[1] = -1;
        else if ((neighbor->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) && neighbor->terrain_rotation != 3)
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

    if (view != TRIAL_TERRAIN_VIEW_NORMAL && !(cell->action & (TRIAL_TERRAIN_WATER | TRIAL_TERRAIN_OVER_WATER |
                                 TRIAL_TERRAIN_CAVE | TRIAL_TERRAIN_PIT |
                                 TRIAL_TERRAIN_WHIRLPOOL | TRIAL_TERRAIN_UNDERGROUND)))
        ModelDrawMode = MODEL_DRAW_WIREFRAME;
    else if (cell->action & TRIAL_TERRAIN_WATER)
        ModelDrawMode = MODEL_DRAW_TEXTURED;
    else
        ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
    for (i = 0; i < count; i++)
        ShadeTrialTerrainFace(cell, &faces[i], samples);

    for (i = 0; i < count; i++, faces++) {
        bank = (faces->texture_page >> TRIAL_TERRAIN_FACE_BANK_SHIFT) & TRIAL_TERRAIN_FACE_BANK_MASK;
        kind = (faces->texture_page >> TRIAL_TERRAIN_FACE_KIND_SHIFT) & TRIAL_TERRAIN_FACE_KIND_MASK;
        level = (faces->texture_page >> TRIAL_TERRAIN_FACE_LEVEL_SHIFT) & TRIAL_TERRAIN_FACE_LEVEL_MASK;
        if (level == 0 && kind == TRIAL_TERRAIN_FACE_TOP &&
            (cell->action == TRIAL_TERRAIN_WATER || cell->action == TRIAL_TERRAIN_WHIRLPOOL) &&
            ((GameTick >> 5) & 1)) {
            faces->uv[0][0] += 63;
            faces->uv[1][0] -= 63;
            faces->uv[2][0] += 63;
            faces->uv[3][0] -= 63;
        }
        if (view != TRIAL_TERRAIN_VIEW_NORMAL) {
            if ((!bank && !(cell->action & TRIAL_TERRAIN_SOLID) && !level) ||
                (view == TRIAL_TERRAIN_VIEW_HIDE_RAISED && !bank && level)) {
                faces->vertex_offset[0] = faces->vertex_offset[1] =
                    faces->vertex_offset[2] = faces->vertex_offset[3] = 0;
            }
        } else {
            faces->texture_page &= 0xff9f;
        }
        if (kind >= TRIAL_TERRAIN_FACE_TOP)
            continue;
        direction = (kind + cell->terrain_rotation) & 3;
        if (((sides & 1) && direction == TRIAL_TERRAIN_FACE_NORTH && limit[bank][0] >= level) ||
            ((sides & 2) && direction == TRIAL_TERRAIN_FACE_EAST && limit[bank][1] >= level) ||
            ((sides & 4) && direction == TRIAL_TERRAIN_FACE_SOUTH && limit[bank][2] >= level) ||
            ((sides & 8) && direction == TRIAL_TERRAIN_FACE_WEST && limit[bank][3] >= level) ||
            (((column == 0 && direction == TRIAL_TERRAIN_FACE_WEST) ||
              (column == TRIAL_MAP_COLUMNS - 1 && direction == TRIAL_TERRAIN_FACE_EAST) ||
              (row == 0 && direction == TRIAL_TERRAIN_FACE_NORTH) ||
              (row == TRIAL_MAP_ROWS - 1 && direction == TRIAL_TERRAIN_FACE_SOUTH)) && bank)) {
            faces->vertex_offset[0] = faces->vertex_offset[1] =
                faces->vertex_offset[2] = faces->vertex_offset[3] = 0;
            continue;
        }
        if (!TrialTerrainMergeFaces)
            continue;
        kind = (faces->texture_page >> TRIAL_TERRAIN_FACE_KIND_SHIFT) & TRIAL_TERRAIN_FACE_KIND_MASK;
        if (!bank && (level == 1 || level == 3) &&
            (cell->heights >> 8) != level) {
            if (cell->action == TRIAL_TERRAIN_SLOPE_TWO_LEVELS && ((cell->heights >> 8) != 4 || level != 1))
                continue;
            if (cell->action == TRIAL_TERRAIN_SLOPE_ONE_LEVEL && level == (cell->heights >> 8) - 1) {
                if (kind == TRIAL_TERRAIN_FACE_SOUTH)
                    continue;
                if (kind == TRIAL_TERRAIN_FACE_NORTH) {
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
                if (kind == TRIAL_TERRAIN_FACE_EAST) {
                    other = &base_faces[i - 3];
                    faces->shade[1][0] = other->shade[0][0];
                    faces->vertex_offset[1] = other->vertex_offset[0];
                    faces->uv[1][1] -= 32;
                } else if (kind == TRIAL_TERRAIN_FACE_WEST) {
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
                   cell->action != TRIAL_TERRAIN_PIT) {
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
