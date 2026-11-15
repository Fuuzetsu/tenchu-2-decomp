#include "texture_effect.h"
#include "gpu_packets.h"
#include "model_draw.h"

void DrawTextureAnimationEffect(Effect *effect)
{
    TextureAnimationEffect *animation = (TextureAnimationEffect *)effect->data;
    DR_MOVE *packet;
    RECT rectangle;

    int frame;
    unsigned char previous = animation->timer--;
    if (previous == 0) {
        frame = animation->frame;
        animation->timer = animation->interval[frame];
        rectangle.x = animation->source_x[frame];
        rectangle.y = animation->source_y[frame];
        rectangle.w = animation->width;
        rectangle.h = animation->height;
        packet = (DR_MOVE *)GsGetWorkBase();
        GsSetWorkBase((unsigned char *)(packet + 1));
        SetDrawMove(packet, &rectangle, animation->target_x, animation->target_y);
        addPrim(CurrentOrderingTable->org, packet);
        animation->frame = (animation->frame + 1) % animation->count;
    }
}
