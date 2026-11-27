#include "trial_editor.h"
#include "gpu_packets.h"

void DrawTrialPatrolLine(short x0, short y0, short x1, short y1, short depth)
{
    LINE_F2 *line = (LINE_F2 *)0x1f800000;
    LINE_F2 *packet = (LINE_F2 *)GsGetWorkBase();

    setLineF2(line);
    setRGB0(line, 16, 16, 128);
    line->x0 = x0;
    line->y0 = y0;
    line->x1 = x1;
    line->y1 = y1;
    *packet = *line;
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase((unsigned char *)(packet + 1));
}
