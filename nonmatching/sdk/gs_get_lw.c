#include "model.h"

void GsGetLw(GsCOORDINATE2 *coordinate, MATRIX *matrix)
{
    int depth = 0;
    int dirty = 100;
    unsigned long stamp;

    /* A current stamp stops the walk. Zero marks a changed local matrix;
     * older nonzero stamps alone do not invalidate a cached world matrix.
     * The value 100 is the no-change sentinel, not a checked stack bound. */
    for (;;) {
        DSTACK[depth] = coordinate;
        if (!coordinate->super) {
            if (coordinate->flg == PSDCNT || coordinate->flg == 0) {
                volatile MATRIX *cache = &coordinate->workm;

                /* Cache storage can include the shared stamp. Complete this
                 * copy before sampling the stamp or publishing the output. */
                *cache = coordinate->coord;
                /* The copy can change PSDCNT; output can change it again. */
                stamp = PSDCNT;
                *matrix = coordinate->workm;
                coordinate->flg = stamp;
            } else if (dirty == 100) {
                *matrix = DSTACK[0]->workm;
                depth = 0;
            } else {
                depth = dirty + 1;
                *matrix = DSTACK[depth]->workm;
            }
            break;
        }
        if (coordinate->flg == PSDCNT) {
            *matrix = coordinate->workm;
            break;
        }
        if (coordinate->flg == 0)
            dirty = depth;
        coordinate = coordinate->super;
        depth++;
    }

    while (depth > 0) {
        GsMulCoord3(matrix, &DSTACK[depth - 1]->coord);
        DSTACK[depth - 1]->workm = *matrix;
        DSTACK[depth - 1]->flg = PSDCNT;
        depth--;
    }
}
