#include "menu_card.h"

int MenuCardLoadState = MENU_CARD_LOAD_INIT;
int MenuCardLoadTicks = 0;
char *MenuCardLoadBuffer = 0;
/* First card slot, Shift-JIS: １. */
char MenuCardPortLabel[] = "\x82\x50";
