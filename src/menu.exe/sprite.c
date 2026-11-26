#include "menu.h"

GsSPRITE *GetMenuSprite(int index)
{
    if (!MenuSprites[index])
        MenuSprites[index] = CreateSprite(&MenuImages[index]);
    return MenuSprites[index];
}
