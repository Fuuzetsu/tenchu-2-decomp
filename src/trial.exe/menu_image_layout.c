#include "trial_menu.h"
#include "menu.h"

void DrawTrialMenuImageLayout(TrialMenuImageLayout *layout)
{
    unsigned char flags;
    GsSPRITE *sprite;
    GsBG *background;

    while ((flags = layout->flags) != MENU_IMAGE_END) {
        if (flags & MENU_IMAGE_SPRITE) {
            sprite = GetTrialMenuSprite(layout->image);
            sprite->attribute &= 0xff3fffff;
            if (flags & MENU_IMAGE_FLIP_X)
                sprite->attribute |= 0x800000;
            if (flags & MENU_IMAGE_FLIP_Y)
                sprite->attribute |= 0x400000;
            if (flags & MENU_IMAGE_HORIZONTAL_STRIP)
                sprite = SliceMenuSpriteHorizontal(sprite, layout->divisions, layout->frame);
            else if (flags & MENU_IMAGE_VERTICAL_STRIP)
                sprite = SliceMenuSpriteVertical(sprite, layout->divisions, layout->frame);
            sprite->x = layout->x;
            sprite->y = layout->y;
            sprite->attribute &= 0x8fffffff;
            sprite->attribute |= (unsigned int)layout->blend << 28;
            sprite->r = layout->r;
            sprite->g = layout->g;
            sprite->b = layout->b;
            DrawSprite(sprite, layout->priority);
        } else if (flags & MENU_IMAGE_BACKGROUND) {
            background = GetTrialMenuBackground(layout->image);
            background->x = layout->x;
            background->y = layout->y;
            background->attribute &= 0x8fffffff;
            background->attribute |= (unsigned int)layout->blend << 28;
            background->r = layout->r;
            background->g = layout->g;
            background->b = layout->b;
            DrawBackground(background, layout->priority);
        }
        layout++;
    }
}
