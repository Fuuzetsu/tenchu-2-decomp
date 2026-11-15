#include "screen_effect.h"

void InitScreenBlendPattern(ScreenBlendCell *cell, short pattern)
{
    int row, column, distance;

    for (row = 0; row < 8; row++) {
        for (column = 0; column < 8; cell++, column++) {
            if (pattern == 0) {
                cell->delay = 0;
                cell->corner[0] = 0;
                cell->corner[1] = 0;
                cell->corner[2] = 0;
                cell->corner[3] = 0;
            } else if (pattern == 1) {
                if (column < 4) {
                    cell->delay = column * 2;
                    cell->corner[0] = 0;
                    cell->corner[1] = 2;
                    cell->corner[2] = 0;
                    cell->corner[3] = 2;
                } else {
                    cell->delay = (7 - column) * 2;
                    cell->corner[0] = 2;
                    cell->corner[1] = 0;
                    cell->corner[2] = 2;
                    cell->corner[3] = 0;
                }
            } else if (pattern == 2) {
                if (row < 4) {
                    cell->delay = row * 2;
                    cell->corner[0] = 0;
                    cell->corner[1] = 0;
                    cell->corner[2] = 2;
                    cell->corner[3] = 2;
                } else {
                    cell->delay = (7 - row) * 2;
                    cell->corner[0] = 2;
                    cell->corner[1] = 2;
                    cell->corner[2] = 0;
                    cell->corner[3] = 0;
                }
            } else if (pattern == 3) {
                if (row == column) {
                    cell->delay = 7;
                    cell->corner[0] = 1;
                    cell->corner[1] = 0;
                    cell->corner[2] = 0;
                    cell->corner[3] = 1;
                } else if (row - column > 0) {
                    cell->delay = (short)(column + 7) - row;
                    cell->corner[0] = 1;
                    cell->corner[1] = 2;
                    cell->corner[2] = 0;
                    cell->corner[3] = 1;
                } else {
                    cell->delay = (short)(row + 7) - column;
                    cell->corner[0] = 1;
                    cell->corner[1] = 0;
                    cell->corner[2] = 2;
                    cell->corner[3] = 1;
                }
            } else if (pattern == 4) {
                distance = column;
                if (column >= 4)
                    distance = 7 - column;
                if (row >= 4)
                    cell->delay = (short)(distance + 7) - row;
                else
                    cell->delay = distance + row;
                if (row < 4) {
                    if (column < 4) {
                        cell->corner[0] = 0;
                        cell->corner[1] = 1;
                        cell->corner[2] = 1;
                        cell->corner[3] = 2;
                    } else {
                        cell->corner[0] = 1;
                        cell->corner[1] = 0;
                        cell->corner[2] = 2;
                        cell->corner[3] = 1;
                    }
                } else if (column < 4) {
                    cell->corner[0] = 1;
                    cell->corner[1] = 2;
                    cell->corner[2] = 0;
                    cell->corner[3] = 1;
                } else {
                    cell->corner[0] = 2;
                    cell->corner[1] = 1;
                    cell->corner[2] = 1;
                    cell->corner[3] = 0;
                }
            }
        }
    }
}
