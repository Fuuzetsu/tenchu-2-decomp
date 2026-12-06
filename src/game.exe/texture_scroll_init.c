#include "texture_effect.h"
#include "gpu_packets.h"
#include "model_draw.h"

void InitTextureScrollEffect(Effect *effect)
{
    TextureScrollEffect *scroll = (TextureScrollEffect *)effect->data;
    DR_MOVE *packet;
    RECT rectangle;

    if (scroll->timer == TEXTURE_SCROLL_COPY) {
        rectangle.x = scroll->target_x;
        rectangle.y = scroll->target_y;
        /* Retail copies the adjacent width/height halfwords as one word. */
        *(int *)&rectangle.w = *(int *)&scroll->rectangle.w;
        packet = (DR_MOVE *)GsGetWorkBase();
        GsSetWorkBase((unsigned char *)(packet + 1));
        SetDrawMove(packet, &rectangle, scroll->buffer_x, scroll->buffer_y);
        addPrim(CurrentOrderingTable->org, packet);
    } else if (scroll->timer >= TEXTURE_SCROLL_START) {
        effect->handler = EFFECT_HANDLER_TEXTURE_SCROLL;
        DrawTextureScrollEffect(effect);
        scroll->timer = scroll->delay;
    }
    /* WAIT submits no move. The handoff increments the reloaded delay too,
     * including byte wrap at 255. */
    scroll->timer++;
}
