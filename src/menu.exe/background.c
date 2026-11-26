#include "menu.h"

GsBG *GetMenuBackground(int index)
{
    if (!MenuBackground)
        MenuBackground = CreateBackground(&MenuImages[index]);
    return MenuBackground;
}
