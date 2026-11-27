#include "trial_editor.h"
#include "gpu_packets.h"

void DrawTrialEditorBorder(RECT *rect, CVECTOR *color, short depth)
{
    LINE_F3 *line = (LINE_F3 *)GsGetWorkBase();

    setLineF3(line);
    setRGB0(line, color->r, color->g, color->b);
    line->x0 = rect->x;
    line->y0 = rect->y;
    line->x1 = rect->x + rect->w;
    line->y1 = rect->y;
    line->x2 = rect->x + rect->w;
    line->y2 = rect->y + rect->h;
    addPrim(CurrentOrderingTable->org + depth, line);
    line++;

    setLineF3(line);
    setRGB0(line, color->r, color->g, color->b);
    line->x0 = rect->x;
    line->y0 = rect->y;
    line->x1 = rect->x;
    line->y1 = rect->y + rect->h;
    line->x2 = rect->x + rect->w;
    line->y2 = rect->y + rect->h;
    addPrim(CurrentOrderingTable->org + depth, line);
    GsSetWorkBase((unsigned char *)(line + 1));
}
