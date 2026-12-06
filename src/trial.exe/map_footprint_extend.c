#include "trial_map.h"

int abs(int value);

/* Extend the cutout around neighboring objects, then reduce rectangular raised
 * masks to ordinary rectangles. The ground mask remains subdivided. */
void ExtendTrialObjectFootprint(TerrainNode *ground, TerrainNode *raised)
{
    enum {
        CLIP_FIRST_ROW = 1,
        CLIP_LAST_ROW = 2,
        CLIP_FIRST_COLUMN = 4,
        CLIP_LAST_COLUMN = 8
    };
    int row = abs(ground->z2 - 3200) / 200;
    int column = (ground->x1 + 3200) / 200;
    unsigned short footprint = ~ground->coverage_mask;
    short mask = 0;
    int first_row, last_row, first_column, last_column;
    int r, c, neighbor, rectangle_index;
    unsigned short coverage;
    short i, left, right, bottom, top;

    /* The first mask records which of the four map edges clip the cutout. */
    first_row = row - 1;
    if (first_row < 0) {
        first_row = row;
        if (footprint == TRIAL_FOOTPRINT_CENTER_MASK) {
            ground->coverage_mask &= 0x9fff;
            mask = CLIP_FIRST_ROW;
        } else if (footprint == TRIAL_FOOTPRINT_X_STRIP_MASK)
            ground->coverage_mask &= 0x000f;
    }
    last_row = row + 1;
    if (last_row >= TRIAL_MAP_ROWS) {
        last_row = row;
        if (footprint == TRIAL_FOOTPRINT_CENTER_MASK) {
            ground->coverage_mask &= 0xfff9;
            mask |= CLIP_LAST_ROW;
        } else if (footprint == TRIAL_FOOTPRINT_X_STRIP_MASK)
            ground->coverage_mask &= 0xf000;
    }
    first_column = column - 1;
    if (first_column < 0) {
        first_column = column;
        if (footprint == TRIAL_FOOTPRINT_CENTER_MASK) {
            ground->coverage_mask &= 0xfeef;
            mask |= CLIP_FIRST_COLUMN;
        } else if (footprint == TRIAL_FOOTPRINT_Z_STRIP_MASK)
            ground->coverage_mask &= 0x8888;
    }
    last_column = column + 1;
    if (last_column >= TRIAL_MAP_COLUMNS) {
        last_column = column;
        if (footprint == TRIAL_FOOTPRINT_CENTER_MASK) {
            ground->coverage_mask &= 0xf77f;
            mask |= CLIP_LAST_COLUMN;
        } else if (footprint == TRIAL_FOOTPRINT_Z_STRIP_MASK)
            ground->coverage_mask &= 0x1111;
    }
    if (footprint == TRIAL_FOOTPRINT_CENTER_MASK) {
        if (mask == (CLIP_FIRST_ROW | CLIP_FIRST_COLUMN))
            ground->coverage_mask &= 0x8eef;
        if (mask == (CLIP_FIRST_ROW | CLIP_LAST_COLUMN))
            ground->coverage_mask &= 0x177f;
        if (mask == (CLIP_LAST_ROW | CLIP_FIRST_COLUMN))
            ground->coverage_mask &= 0xfee8;
        if (mask == (CLIP_LAST_ROW | CLIP_LAST_COLUMN))
            ground->coverage_mask &= 0xf771;
    }
    for (r = first_row; r <= last_row; r++) {
        for (c = first_column; c <= last_column; c++) {
            if (r == row && c == column)
                continue;
            neighbor = (r - row + 1) * 3 + (c - column + 1);
            mask = GetTrialObjectFootprint(r, c, ground->y);
            switch (footprint) {
            case TRIAL_FOOTPRINT_CENTER_MASK:
                if (!((unsigned short)mask & TrialFootprintNeighborTests[neighbor]))
                    ground->coverage_mask &= TrialFootprintNeighborMasks[neighbor];
                break;
            case TRIAL_FOOTPRINT_X_STRIP_MASK:
                if (neighbor == 1 && (mask & 0x000f) != 0x000f)
                    ground->coverage_mask &= 0x0fff;
                if (neighbor == 7 && (mask & 0xf000) != 0xf000)
                    ground->coverage_mask &= 0xfff0;
                break;
            case TRIAL_FOOTPRINT_Z_STRIP_MASK:
                if (neighbor == 3 && (mask & 0x8008) != 0x8008)
                    ground->coverage_mask &= 0xeeee;
                if (neighbor == 5 && (mask & 0x1001) != 0x1001)
                    ground->coverage_mask &= 0x7777;
                break;
            /* Half-cell shapes do not extend into adjacent cells. */
            case TRIAL_FOOTPRINT_LOW_Z_MASK:
            case TRIAL_FOOTPRINT_LOW_X_MASK:
            case TRIAL_FOOTPRINT_HIGH_Z_MASK:
            case TRIAL_FOOTPRINT_HIGH_X_MASK:
                break;
            }
        }
    }
    if (!raised)
        return;
    left = bottom = right = top = 4;
    raised->coverage_mask = ~ground->coverage_mask;
    for (rectangle_index = 0; TrialRectangularFootprints[rectangle_index];
         rectangle_index++) {
        if (TrialRectangularFootprints[rectangle_index] != raised->coverage_mask)
            continue;
        mask = TrialRectangularFootprints[rectangle_index];
        for (i = 0; i < 4; i++) {
            if (mask & (15 << (i * 4))) {
                if (bottom > i)
                    bottom = i;
                if (top > 3 - i)
                    top = 3 - i;
            }
        }
        /* Fold the four rows together to locate the occupied columns. */
        coverage = raised->coverage_mask;
        footprint = (coverage & 15) | ((coverage & 0xf0) >> 4) |
               ((coverage & 0xf00) >> 8) | (coverage >> 12);
        for (i = 0; i < 4; i++) {
            if ((footprint >> i) & 1) {
                if (left > i)
                    left = i;
                if (right > 3 - i)
                    right = 3 - i;
            }
        }
        raised->coverage_mask = TERRAIN_COVERAGE_FULL;
        raised->x1 += left * 50;
        raised->x2 -= right * 50;
        raised->z1 += bottom * 50;
        raised->z2 -= top * 50;
        break;
    }
}
