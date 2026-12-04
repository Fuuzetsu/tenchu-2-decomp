#include "camera.h"
#include "model_draw.h"
#include "screen_effect.h"

void *memset(void *destination, int value, unsigned int size);

void InitGraphicsSystem(void)
{
    SetVideoMode(0);
    SetDispMask(0);
    GsInitGraph(320, 240, 0x34, 1, 0);
    GsDefDispBuff(0, 0, 0, 240);
    GsInit3D();
    GsSetProjection(300);
    memset(&CameraReferenceView, 0, sizeof(CameraReferenceView));
    GsSetRefView2(&CameraReferenceView);
    ModelDepthLimit = 1750;
    OrderingTables[0].length = OrderingTables[1].length = ORDERING_TABLE_BITS;
    OrderingTables[0].org = OrderingTags;
    GameTick = 0;
    OrderingTables[1].org = &OrderingTags[ORDERING_SECOND_PAGE_TAG];
    DrawingPage = 0;
    CurrentDrawPackets = DrawPackets[0];
    GsSetWorkBase(CurrentDrawPackets);
    CurrentOrderingTable = &OrderingTables[DrawingPage];
    GsClearOt(0, 0, CurrentOrderingTable);
    FntLoad(960, 256);
    FntOpen(-144, -104, 288, 208, 0, 2048);
}
