#include "texture_effect.h"
#include "gpu_packets.h"
#include "model_draw.h"

void DrawTextureScrollEffect(Effect *effect)
{
    TextureScrollEffect *scroll = (TextureScrollEffect *)effect->data;
    DR_MOVE *packet;
    RECT top_left, top_right, bottom_left, bottom_right;
    short split_x = 0, split_y = 0;
    short difference;
    int wrap_x = 0, wrap_y = 0;

    unsigned char previous = scroll->timer--;
    if (previous == 0) {
        scroll->timer = scroll->interval;
        top_left = top_right = bottom_left = bottom_right = scroll->rectangle;
        difference = scroll->buffer_x - scroll->rectangle.x;
        if (difference < 0) {
            wrap_x = 1;
            top_left.w = bottom_left.w = difference + scroll->rectangle.w;
            split_x = scroll->target_x + top_left.w;
            top_right.w = bottom_right.w = scroll->rectangle.w - top_left.w;
        }
        difference = scroll->buffer_y - scroll->rectangle.y;
        if (difference < 0) {
            wrap_y = 1;
            top_left.h = top_right.h = difference + scroll->rectangle.h;
            split_y = scroll->target_y + top_left.h;
            bottom_left.h = bottom_right.h = scroll->rectangle.h - top_left.h;
        }
        packet = (DR_MOVE *)GsGetWorkBase();
        SetDrawMove(packet, &top_left, scroll->target_x, scroll->target_y);
        addPrim(CurrentOrderingTable->org, packet);
        if (wrap_x) {
            packet++;
            top_right.x = scroll->buffer_x;
            SetDrawMove(packet, &top_right, split_x, scroll->target_y);
            addPrim(CurrentOrderingTable->org, packet);
        }
        if (wrap_y) {
            packet++;
            bottom_left.y = scroll->buffer_y;
            SetDrawMove(packet, &bottom_left, scroll->target_x, split_y);
            addPrim(CurrentOrderingTable->org, packet);
        }
        if (wrap_x & wrap_y) {
            packet++;
            bottom_right.x = scroll->buffer_x;
            bottom_right.y = scroll->buffer_y;
            SetDrawMove(packet, &bottom_right, split_x, split_y);
            addPrim(CurrentOrderingTable->org, packet);
        }
        scroll->rectangle.x = scroll->buffer_x +
            (scroll->rectangle.x - scroll->buffer_x + scroll->step_x +
             scroll->rectangle.w) % scroll->rectangle.w;
        scroll->rectangle.y = scroll->buffer_y +
            (scroll->rectangle.y - scroll->buffer_y + scroll->step_y +
             scroll->rectangle.h) % scroll->rectangle.h;
        GsSetWorkBase((unsigned char *)(packet + 1));
    }
}
