#include "model_draw.h"
#include "screen_effect.h"
#include "file.h"

int VSync(int mode);

enum {
    PRESENT_COMPACT_AND_WAIT = 1,
    PRESENT_WAIT_NEXT = 2,
    PRESENT_ADVANCE_THREE = 4
};

short PresentFrame(short interval)
{
    int elapsed, mode;

    MenuGlyphCursor = 0;
    DrawPacketBytes = GsGetWorkBase() - DrawPackets[0] - DrawingPage * DRAW_BUFFER_BYTES;
    if (DrawPacketBytes >= DRAW_BUFFER_BYTES) {
        ResetGraph(1);
        DrawingPage = 1 - DrawingPage;
        CurrentDrawPackets = DrawPackets[DrawingPage];
        GsSetWorkBase(CurrentDrawPackets);
    } else {
        if (interval >= 0) {
            DrawSync(0);
            elapsed = VSync(1);
            if (interval)
                FrameLateness = elapsed - interval * 240;
            else
                FrameLateness = elapsed - 240;
            mode = PRESENT_COMPACT_AND_WAIT;
            if (FrameLateness >= 0) {
                mode = PRESENT_COMPACT_AND_WAIT | PRESENT_ADVANCE_THREE;
                if (FileReadRemainingSectors == 0) {
                    LateFramePhase = (LateFramePhase + 1) % 7;
                    mode = 0;
                    if (LateFramePhase == 0)
                        mode = PRESENT_WAIT_NEXT | PRESENT_ADVANCE_THREE;
                }
            }
            if (mode & PRESENT_COMPACT_AND_WAIT) {
                CompactOrderingTable();
                VSync(interval);
            } else if (mode & PRESENT_WAIT_NEXT)
                VSync(0);
            if (mode & PRESENT_ADVANCE_THREE)
                GameTick += 3;
            else
                GameTick++;
        }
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
