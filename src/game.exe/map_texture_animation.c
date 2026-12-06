#include "map_model.h"
#include "texture_effect.h"

void InitMapTextureAnimations(short map)
{
    TextureAnimationEffect *texture, *palette;

    if (MapTextureAnimations[map].target_palette_y != -1) {
        texture = CreateTextureAnimationEffect();
        texture->height = 32;
        texture->width = 8;
        texture->frame_count = TEXTURE_ANIMATION_FRAME_CAPACITY;
        texture->target_x = 400;
        texture->target_y = 0;
        texture->source_x[0] = 408;
        texture->source_y[0] = 0;
        texture->source_x[1] = 408;
        texture->source_y[1] = 32;
        texture->source_x[2] = 400;
        texture->source_y[2] = 32;
        texture->source_x[3] = 408;
        texture->source_y[3] = 0;
        texture->source_x[4] = 400;
        texture->source_y[4] = 32;
        texture->source_x[5] = 408;
        texture->source_y[5] = 32;
        texture->source_x[6] = 408;
        texture->source_y[6] = 0;
        texture->source_x[7] = 400;
        texture->source_y[7] = 32;
        palette = CreateTextureAnimationEffect();
        palette->height = 1;
        palette->width = 16;
        palette->frame_count = TEXTURE_ANIMATION_FRAME_CAPACITY;
        palette->target_x = 944;
        palette->target_y = MapTextureAnimations[map].target_palette_y;
        palette->source_x[0] = palette->source_x[1] = palette->source_x[2] =
        palette->source_x[3] = palette->source_x[4] = palette->source_x[5] =
        palette->source_x[6] = palette->source_x[7] = 944;
        palette->source_y[0] = MapTextureAnimations[map].palette_frames_y[0];
        palette->source_y[1] = MapTextureAnimations[map].palette_frames_y[2];
        palette->source_y[2] = MapTextureAnimations[map].palette_frames_y[1];
        palette->source_y[3] = MapTextureAnimations[map].palette_frames_y[0];
        palette->source_y[4] = MapTextureAnimations[map].palette_frames_y[1];
        palette->source_y[5] = MapTextureAnimations[map].palette_frames_y[2];
        palette->source_y[6] = MapTextureAnimations[map].palette_frames_y[0];
        palette->source_y[7] = MapTextureAnimations[map].palette_frames_y[1];
        texture->delay[0] = palette->delay[0] = 3;
        texture->delay[1] = palette->delay[1] = 1;
        texture->delay[2] = palette->delay[2] = 2;
        texture->delay[3] = palette->delay[3] = 4;
        texture->delay[4] = palette->delay[4] = 3;
        texture->delay[5] = palette->delay[5] = 1;
        texture->delay[6] = palette->delay[6] = 2;
        texture->delay[7] = palette->delay[7] = 1;
    }
}
