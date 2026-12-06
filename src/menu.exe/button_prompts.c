#include "file.h"
#include "memory.h"
#include "menu.h"

/* RELEASE frees both cached atlases. Other negative first arguments preload
 * them. A missing second prompt also suppresses the third; indices are unchecked. */

void DrawMenuButtonPrompts(short first, short second, short third)
{
    short count;
    int x, label_x, label_advance;
    short index;
    unsigned short prompt;
    void *data;
    GsSPRITE *sprite;

    if (first == MENU_PROMPT_RELEASE) {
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
        if (second != MENU_PROMPT_NONE) {
            count = 3;
            if (third == MENU_PROMPT_NONE)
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
            x = -((MenuButtonSprite->w + MenuButtonLabelSprite->w + MENU_PROMPT_GAP)
                  * count >> 1);
            for (index = 0; index < count; index++) {
                switch (index) {
                case 0: prompt = first; break;
                case 1: prompt = second; break;
                case 2: prompt = third; break;
                }
                sprite = SliceMenuSpriteVertical(MenuButtonSprite,
                    MENU_PROMPT_BUTTON_FRAMES, prompt & MENU_PROMPT_FRAME_MASK);
                sprite->x = x + (MenuButtonSprite->w >> 1);
                sprite->y = MenuButtonPromptY;
                DrawSprite(sprite, 1);
                label_x = x + MenuButtonSprite->w;
                sprite = SliceMenuSpriteVertical(MenuButtonLabelSprite,
                    MENU_PROMPT_LABEL_FRAMES,
                    (prompt >> MENU_PROMPT_LABEL_SHIFT) & MENU_PROMPT_FRAME_MASK);
                sprite->x = label_x + (MenuButtonLabelSprite->w >> 1);
                sprite->y = MenuButtonPromptY;
                DrawSprite(sprite, 1);
                label_advance = MenuButtonLabelSprite->w + MENU_PROMPT_GAP;
                x = label_x + label_advance;
            }
        }
    }
}
