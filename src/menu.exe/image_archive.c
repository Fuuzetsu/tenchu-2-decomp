#include "file.h"
#include "menu.h"

short SetMenuImageArchive(void *data)
{
    PointerBundle *bundle;
    int i;

    if (!data) {
        for (i = 0; i < MENU_IMAGE_COUNT; i++) {
            if (MenuSprites[i]) {
                FreeSprite(MenuSprites[i]);
                MenuSprites[i] = 0;
            }
        }
        if (MenuBackground) {
            FreeBackground(MenuBackground);
            MenuBackground = 0;
        }
        return 0;
    }

    bundle = RelocatePointerBundle(data);
    for (i = 0; i < (int)(bundle->count & ~POINTER_BUNDLE_RELOCATED); i++)
        MenuImages[i] = *LoadTimImage((unsigned long *)bundle->entries[i]);
    FreePointerBundle(bundle);
    return i;
}
