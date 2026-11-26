#include "trial_map.h"

int abs(int value);

/* Extend the cutout around neighboring objects, then reduce rectangular raised
 * masks to ordinary rectangles. The ground mask remains subdivided. */
void ExtendTrialObjectFootprint(TerrainNode *ground, TerrainNode *raised)
{
    int row = abs(ground->z2 - 3200) / 200;
    int column = (ground->x1 + 3200) / 200;
    unsigned short footprint = ~ground->division;
    short edges = 0;
    int first_row, last_row, first_column, last_column;
    int r, c, neighbor;
    short mask, *rectangle;
    short i, left, right, bottom, top;

    first_row = row - 1;
    if (first_row < 0) {
        first_row = row;
        if (footprint == 0x0660) {
            ground->division &= 0x9fff;
            edges = 1;
        } else if (footprint == 0x0ff0)
            ground->division &= 0x000f;
    }
    last_row = row + 1;
    if (last_row >= 32) {
        last_row = row;
        if (footprint == 0x0660) {
            ground->division &= 0xfff9;
            edges |= 2;
        } else if (footprint == 0x0ff0)
            ground->division &= 0xf000;
    }
    first_column = column - 1;
    if (first_column < 0) {
        first_column = column;
        if (footprint == 0x0660) {
            ground->division &= 0xfeef;
            edges |= 4;
        } else if (footprint == 0x6666)
            ground->division &= 0x8888;
    }
    last_column = column + 1;
    if (last_column >= 32) {
        last_column = column;
        if (footprint == 0x0660) {
            ground->division &= 0xf77f;
            edges |= 8;
        } else if (footprint == 0x6666)
            ground->division &= 0x1111;
    }
    if (footprint == 0x0660) {
        if (edges == 5)
            ground->division &= 0x8eef;
        if (edges == 9)
            ground->division &= 0x177f;
        if (edges == 6)
            ground->division &= 0xfee8;
        if (edges == 10)
            ground->division &= 0xf771;
    }
    for (r = first_row; r <= last_row; r++) {
        for (c = first_column; c <= last_column; c++) {
            if (r == row && c == column)
                continue;
            neighbor = (r - row + 1) * 3 + (c - column + 1);
            mask = GetTrialObjectFootprint(r, c, ground->y);
            switch (footprint) {
            case 0x0660:
                if (!((unsigned short)mask & TrialFootprintNeighborTests[neighbor]))
                    ground->division &= TrialFootprintNeighborMasks[neighbor];
                break;
            case 0x0ff0:
                if (neighbor == 1 && (mask & 0x000f) != 0x000f)
                    ground->division &= 0x0fff;
                if (neighbor == 7 && (mask & 0xf000) != 0xf000)
                    ground->division &= 0xfff0;
                break;
            case 0x6666:
                if (neighbor == 3 && (mask & 0x8008) != 0x8008)
                    ground->division &= 0xeeee;
                if (neighbor == 5 && (mask & 0x1001) != 0x1001)
                    ground->division &= 0x7777;
                break;
            /* Half-cell shapes do not extend into adjacent cells. */
            case 0x00ff:
            case 0x3333:
            case 0xff00:
            case 0xcccc:
                break;
            }
        }
    }
    if (!raised)
        return;
    left = right = bottom = top = 4;
    raised->division = ~ground->division;
    for (rectangle = TrialRectangularFootprints; *rectangle; rectangle++) {
        if (*rectangle != raised->division)
            continue;
        mask = *rectangle;
        for (i = 0; i < 4; i++) {
            if (mask & (15 << (i * 4))) {
                if (i < bottom)
                    bottom = i;
                if (3 - i < top)
                    top = 3 - i;
            }
        }
        mask = raised->division;
        mask = (mask & 15) | ((mask & 0xf0) >> 4) |
               ((mask & 0xf00) >> 8) | ((unsigned short)mask >> 12);
        for (i = 0; i < 4; i++) {
            if ((mask >> i) & 1) {
                if (i < left)
                    left = i;
                if (3 - i < right)
                    right = 3 - i;
            }
        }
        raised->division = -1;
        raised->x1 += left * 50;
        raised->x2 -= right * 50;
        raised->z1 += bottom * 50;
        raised->z2 -= top * 50;
        break;
    }
}
