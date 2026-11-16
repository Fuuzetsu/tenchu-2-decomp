#include "model_draw.h"
#include "screen_effect.h"

int VSync(int mode);

short SwitchDrawingBuffer(short interval)
{
    int work, packets;

    work = (int)GsGetWorkBase();
    packets = (int)DrawPackets[0];
    DrawPacketBytes = work - packets - DrawingPage * 0x14000;
    if (DrawPacketBytes >= 0x14000)
        ResetGraph(1);
    else {
        if (interval >= 0) {
            DrawSync(0);
            CompactOrderingTable();
            VSync(interval);
            GameTick++;
        }
        GsSwapDispBuff();
        GsSortClear(BackgroundRed, BackgroundGreen, BackgroundBlue,
                    CurrentOrderingTable);
        GsDrawOt(CurrentOrderingTable);
    }
    DrawingPage = 1 - DrawingPage;
    CurrentDrawPackets = (unsigned char *)(DrawingPage * 0x14000 + packets);
    GsSetWorkBase(CurrentDrawPackets);
    CurrentOrderingTable = &OrderingTables[DrawingPage];
    GsClearOt(0, 0, CurrentOrderingTable);
    return DrawingPage;
}
