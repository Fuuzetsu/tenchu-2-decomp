#include "effect.h"
#include "gpu_packets.h"
#include "model_draw.h"
#include "screen_effect.h"

typedef struct ScreenBlendPacket {
    DR_TPAGE page;
    SPRT sprite;
} ScreenBlendPacket;

#define QueueBlendSprite(source, x, y) \
    packet->sprite = (source); \
    setRGB0(&packet->sprite, intensity, intensity, intensity); \
    setDrawTPage(&packet->page, 0, 1, getTPage(2, blend, x, y)); \
    MargePrim(&packet->page, &packet->sprite); \
    addPrim(CurrentOrderingTable->org + depth, packet)

void DrawScreenBlend(short intensity, int unused, int blend, int depth)
{
    ScreenBlendPacket *packet;
    int elapsed;

    PrepareScreenBlend(0);
    elapsed = GameTick - ScreenBlendTick;
    ScreenBlendTick = GameTick;
    if (elapsed < 9) {
        packet = (ScreenBlendPacket *)GsGetWorkBase();
        if (DrawingPage == 0) {
            QueueBlendSprite(ScreenBlendPage0Left, 0, 0);
            packet++;
            QueueBlendSprite(ScreenBlendPage0Right, 128, 0);
        } else {
            QueueBlendSprite(ScreenBlendPage1UpperLeft, 0, 0);
            packet++;
            QueueBlendSprite(ScreenBlendPage1LowerLeft, 0, 256);
            packet++;
            QueueBlendSprite(ScreenBlendPage1UpperRight, 128, 0);
            packet++;
            QueueBlendSprite(ScreenBlendPage1LowerRight, 128, 256);
        }
        GsSetWorkBase((unsigned char *)(packet + 1));
    }
}
