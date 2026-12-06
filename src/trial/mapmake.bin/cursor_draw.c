#include "trial_editor.h"
#include "geometry.h"
#include "gpu_packets.h"

void DrawTrialEditorCursor(void)
{
    TrialMapCell *cell;
    POLY_F4 *quad;
    DR_TPAGE *page;
    int level, i, depth;
    short height, slope;

    cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
    if (TrialEditorTerrainView != TRIAL_TERRAIN_VIEW_NORMAL && (cell->action & TRIAL_TERRAIN_WATER))
        height = (cell->heights & 255) * 1000;
    else {
        level = cell->heights >> 8;
        if (level != 6)
            height = -(level * 1000);
        else
            height = -7000;
    }
    if (cell->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS)
        slope = 0;
    else if (cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL)
        slope = 1;
    else
        slope = 2;
    for (i = 0; i < 4; i++)
        TrialEditorCursorCorners[i].vy = height + TrialEditorCursorSlopeHeights[slope][i];

    quad = (POLY_F4 *)GsGetWorkBase();
    *quad = TrialEditorCursorQuad;
    depth = RotTransPers4(&TrialEditorCursorCorners[0], &TrialEditorCursorCorners[1],
                         &TrialEditorCursorCorners[2], &TrialEditorCursorCorners[3],
                         (long *)&quad->x0, (long *)&quad->x1,
                         (long *)&quad->x2, (long *)&quad->x3, 0, 0) >> 2;
    /* This editor cursor retains the unchecked depth and four-entry bias. */
    addPrim(CurrentOrderingTable->org + depth + 4, quad);
    page = (DR_TPAGE *)(quad + 1);
    setDrawTPage(page, 0, 1, getTPage(0, 0, 640, 0));
    addPrim(CurrentOrderingTable->org + depth + 4, page);
    GsSetWorkBase((unsigned char *)(page + 1));
}
