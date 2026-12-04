#include "model_draw.h"
#include "pad.h"

extern int GameTick;

short PresentFrame(short interval)
{
    DrawPacketBytes = GsGetWorkBase() - DrawPackets[0] - DrawingPage * DRAW_BUFFER_BYTES;
    if (DrawPacketBytes >= DRAW_BUFFER_BYTES) {
        ResetGraph(1);
        DrawingPage = 1 - DrawingPage;
        CurrentDrawPackets = DrawPackets[DrawingPage];
        GsSetWorkBase(CurrentDrawPackets);
    } else {
        if (interval >= 0) {
            DrawSync(0);
            VSync(interval);
        }
        GameTick++;
        GsSwapDispBuff();
        GsSortClear(BackgroundRed, BackgroundGreen, BackgroundBlue,
                    CurrentOrderingTable);
        GsDrawOt(CurrentOrderingTable);
        DrawingPage = 1 - DrawingPage;
        CurrentDrawPackets = DrawPackets[DrawingPage];
        GsSetWorkBase(CurrentDrawPackets);
    }
    CurrentOrderingTable = &OrderingTables[DrawingPage];
    GsClearOt(0, 0, CurrentOrderingTable);
    return DrawingPage;
}
