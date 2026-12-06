#include "screen_effect.h"

void InitScreenBlendPattern(ScreenBlendCell *cell, short pattern)
{
    int row, column, distance;

    /* Unknown pattern IDs leave every existing cell unchanged. */
    for (row = 0; row < SCREEN_BLEND_GRID_HEIGHT; row++) {
        for (column = 0; column < SCREEN_BLEND_GRID_WIDTH; cell++, column++) {
            if (pattern == SCREEN_BLEND_UNIFORM) {
                cell->delay = 0;
                cell->corner_delay[0] = 0;
                cell->corner_delay[1] = 0;
                cell->corner_delay[2] = 0;
                cell->corner_delay[3] = 0;
            } else if (pattern == SCREEN_BLEND_SIDE_GRADIENT) {
                if (column < 4) {
                    cell->delay = column * 2;
                    cell->corner_delay[0] = 0;
                    cell->corner_delay[1] = 2;
                    cell->corner_delay[2] = 0;
                    cell->corner_delay[3] = 2;
                } else {
                    cell->delay = (7 - column) * 2;
                    cell->corner_delay[0] = 2;
                    cell->corner_delay[1] = 0;
                    cell->corner_delay[2] = 2;
                    cell->corner_delay[3] = 0;
                }
            } else if (pattern == SCREEN_BLEND_TOP_BOTTOM_GRADIENT) {
                if (row < 4) {
                    cell->delay = row * 2;
                    cell->corner_delay[0] = 0;
                    cell->corner_delay[1] = 0;
                    cell->corner_delay[2] = 2;
                    cell->corner_delay[3] = 2;
                } else {
                    cell->delay = (7 - row) * 2;
                    cell->corner_delay[0] = 2;
                    cell->corner_delay[1] = 2;
                    cell->corner_delay[2] = 0;
                    cell->corner_delay[3] = 0;
                }
            } else if (pattern == SCREEN_BLEND_DIAGONAL_GRADIENT) {
                if (row == column) {
                    cell->delay = 7;
                    cell->corner_delay[0] = 1;
                    cell->corner_delay[1] = 0;
                    cell->corner_delay[2] = 0;
                    cell->corner_delay[3] = 1;
                } else if (row - column > 0) {
                    cell->delay = (short)(column + 7) - row;
                    cell->corner_delay[0] = 1;
                    cell->corner_delay[1] = 2;
                    cell->corner_delay[2] = 0;
                    cell->corner_delay[3] = 1;
                } else {
                    cell->delay = (short)(row + 7) - column;
                    cell->corner_delay[0] = 1;
                    cell->corner_delay[1] = 0;
                    cell->corner_delay[2] = 2;
                    cell->corner_delay[3] = 1;
                }
            } else if (pattern == SCREEN_BLEND_CORNER_GRADIENT) {
                distance = column;
                if (column >= 4)
                    distance = 7 - column;
                if (row >= 4)
                    cell->delay = (short)(distance + 7) - row;
                else
                    cell->delay = distance + row;
                if (row < 4) {
                    if (column < 4) {
                        cell->corner_delay[0] = 0;
                        cell->corner_delay[1] = 1;
                        cell->corner_delay[2] = 1;
                        cell->corner_delay[3] = 2;
                    } else {
                        cell->corner_delay[0] = 1;
                        cell->corner_delay[1] = 0;
                        cell->corner_delay[2] = 2;
                        cell->corner_delay[3] = 1;
                    }
                } else if (column < 4) {
                    cell->corner_delay[0] = 1;
                    cell->corner_delay[1] = 2;
                    cell->corner_delay[2] = 0;
                    cell->corner_delay[3] = 1;
                } else {
                    cell->corner_delay[0] = 2;
                    cell->corner_delay[1] = 1;
                    cell->corner_delay[2] = 1;
                    cell->corner_delay[3] = 0;
                }
            }
        }
    }
}
