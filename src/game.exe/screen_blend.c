#include "effect.h"
#include "gpu_packets.h"
#include "model_draw.h"
#include "screen_effect.h"

typedef struct ScreenBlendPacket {
    DR_TPAGE page;
    SPRT sprite;
} ScreenBlendPacket;

static inline void QueueBlendSprite(ScreenBlendPacket *packet, const SPRT *source,
                                   short intensity, int blend, int depth, int x, int y)
{
    packet->sprite = *source;
    setRGB0(&packet->sprite, intensity, intensity, intensity);
    setDrawTPage(&packet->page, 0, 1, getTPage(2, blend, x, y));
    MargePrim(&packet->page, &packet->sprite);
    addPrim(CurrentOrderingTable->org + depth, packet);
}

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
            QueueBlendSprite(packet, &ScreenBlendPage0Left, intensity, blend, depth, 0, 0);
            packet++;
            QueueBlendSprite(packet, &ScreenBlendPage0Right, intensity, blend, depth, 128, 0);
        } else {
            QueueBlendSprite(packet, &ScreenBlendPage1UpperLeft, intensity, blend, depth, 0, 0);
            packet++;
            QueueBlendSprite(packet, &ScreenBlendPage1LowerLeft, intensity, blend, depth, 0, 256);
            packet++;
            QueueBlendSprite(packet, &ScreenBlendPage1UpperRight, intensity, blend, depth, 128, 0);
            packet++;
            QueueBlendSprite(packet, &ScreenBlendPage1LowerRight, intensity, blend, depth, 128, 256);
        }
        GsSetWorkBase((unsigned char *)(packet + 1));
    }
}
