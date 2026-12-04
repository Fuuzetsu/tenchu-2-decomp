#include "model_draw.h"
#include "screen_effect.h"
#include "file.h"

int VSync(int mode);

enum {
    PRESENT_COMPACT_AND_WAIT = 1,
    PRESENT_WAIT_NEXT = 2,
    PRESENT_ADVANCE_THREE = 4,
    PRESENT_TICK_BUDGET = 240,
    PRESENT_LATE_FRAME_PERIOD = 7,
    PRESENT_LATE_TICK_STEP = 3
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
                FrameLateness = elapsed - interval * PRESENT_TICK_BUDGET;
            else
                FrameLateness = elapsed - PRESENT_TICK_BUDGET;
            mode = PRESENT_COMPACT_AND_WAIT;
            if (FrameLateness >= 0) {
                mode = PRESENT_COMPACT_AND_WAIT | PRESENT_ADVANCE_THREE;
                if (FileReadRemainingSectors == 0) {
                    LateFramePhase = (LateFramePhase + 1) % PRESENT_LATE_FRAME_PERIOD;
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
                GameTick += PRESENT_LATE_TICK_STEP;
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
