#include "file.h"
#include "memory.h"
#include "menu.h"

/* -1 frees both cached atlases. Other negative first arguments preload them.
 * Each prompt packs the button in its low nibble and the label in its high one. */

void DrawMenuButtonPrompts(short first, short second, short third)
{
    short count;
    int x, label_x, label_advance;
    short index;
    unsigned short prompt;
    void *data;
    GsSPRITE *sprite;

    if (first == -1) {
        if (MenuButtonSprite) {
            FreeSprite(MenuButtonSprite);
            MenuButtonSprite = 0;
        }
        if (MenuButtonLabelSprite) {
            FreeSprite(MenuButtonLabelSprite);
            MenuButtonLabelSprite = 0;
        }
    } else {
        count = 1;
        if (second != -1) {
            count = 3;
            if (third == -1)
                count = 2;
        }
        if (!MenuButtonSprite) {
            data = LoadFile(MenuButtonImagePath);
            MenuButtonSprite = CreateSprite(LoadTimImage(data));
            vfree(data);
        }
        if (!MenuButtonLabelSprite) {
            data = LoadFile(MenuButtonLabelImagePath);
            MenuButtonLabelSprite = CreateSprite(LoadTimImage(data));
            vfree(data);
        }
        /* Other negative first arguments preload without drawing. */
        if (first >= 0) {
            x = -((MenuButtonSprite->w + MenuButtonLabelSprite->w + 8) * count >> 1);
            for (index = 0; index < count; index++) {
                switch (index) {
                case 0: prompt = first; break;
                case 1: prompt = second; break;
                case 2: prompt = third; break;
                }
                sprite = SliceMenuSpriteVertical(MenuButtonSprite, 5, prompt & 15);
                sprite->x = x + (MenuButtonSprite->w >> 1);
                sprite->y = MenuButtonPromptY;
                DrawSprite(sprite, 1);
                label_x = x + MenuButtonSprite->w;
                sprite = SliceMenuSpriteVertical(MenuButtonLabelSprite, 12,
                                                  (prompt >> 4) & 15);
                sprite->x = label_x + (MenuButtonLabelSprite->w >> 1);
                sprite->y = MenuButtonPromptY;
                DrawSprite(sprite, 1);
                label_advance = MenuButtonLabelSprite->w + 8;
                x = label_x + label_advance;
            }
        }
    }
}
