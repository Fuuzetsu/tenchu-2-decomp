#include "menu.h"

void DrawMenuImageLayout(MenuImageLayout *layout)
{
    unsigned char flags;
    GsSPRITE *sprite;
    GsBG *background;

    while ((flags = layout->flags.bits) != MENU_IMAGE_END) {
        if (flags & MENU_IMAGE_SPRITE) {
            sprite = GetMenuSprite(layout->image);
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
            DrawSprite(sprite, layout->priority);
        } else if (flags & MENU_IMAGE_BACKGROUND) {
            background = GetMenuBackground(layout->image);
            background->x = layout->x;
            background->y = layout->y;
            DrawBackground(background, layout->priority);
        }
        layout++;
    }
}
