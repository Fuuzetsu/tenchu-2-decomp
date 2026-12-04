#include "texture_effect.h"
#include "gpu_packets.h"
#include "model_draw.h"

void InitTextureScrollEffect(Effect *effect)
{
    TextureScrollEffect *scroll = (TextureScrollEffect *)effect->data;
    DR_MOVE *packet;
    RECT rectangle;

    if (scroll->timer == 0) {
        rectangle.x = scroll->target_x;
        rectangle.y = scroll->target_y;
        *(int *)&rectangle.w = *(int *)&scroll->rectangle.w;
        packet = (DR_MOVE *)GsGetWorkBase();
        GsSetWorkBase((unsigned char *)(packet + 1));
        SetDrawMove(packet, &rectangle, scroll->buffer_x, scroll->buffer_y);
        addPrim(CurrentOrderingTable->org, packet);
    } else if (scroll->timer >= 2) {
        effect->handler = EFFECT_HANDLER_TEXTURE_SCROLL;
        DrawTextureScrollEffect(effect);
        scroll->timer = scroll->interval;
    }
    scroll->timer++;
}
