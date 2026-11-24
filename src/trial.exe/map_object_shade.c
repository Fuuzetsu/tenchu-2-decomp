#include "trial_map.h"

void ShadeTrialObjectTerrain(int row, int column, int height, short rotation)
{
    int columns[4], rows[4], xs[4], zs[4];
    int i;

    zs[0] = (4 - row % 8) * 2000 - 1000;
    xs[0] = (column % 8 - 4) * 2000 + 1000;
    rows[0] = row / 8;
    columns[0] = column / 8;
    if (row < 4 || (row < 27 && row % 8 >= 4)) {
        rows[1] = rows[0];
        rows[2] = rows[3] = rows[0] + 1;
        zs[1] = zs[0];
        zs[2] = zs[3] = zs[0] + 16000;
    } else {
        rows[1] = rows[0];
        rows[2] = rows[3] = rows[0] - 1;
        zs[1] = zs[0];
        zs[2] = zs[3] = zs[0] - 16000;
    }
    if (column < 4 || (column < 27 && column % 8 >= 4)) {
        columns[2] = columns[0];
        columns[1] = columns[3] = columns[0] + 1;
        xs[2] = xs[0];
        xs[1] = xs[3] = xs[0] - 16000;
    } else {
        columns[2] = columns[0];
        columns[1] = columns[3] = columns[0] - 1;
        xs[2] = xs[0];
        xs[1] = xs[3] = xs[0] + 16000;
    }
    for (i = 0; i < 4; i++)
        ShadeTrialTerrainModel(rows[i], columns[i], xs[i], height, zs[i], rotation);
}
