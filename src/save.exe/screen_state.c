#include "menu_card.h"
#include "save_menu.h"

int SaveScreenState = MENU_CARD_SAVE_INIT;
int SaveScreenTicks = 0;
int SaveScreenChoice = MENU_CARD_NO;
char *SaveScreenBuffer = 0;
/* Slot label, Shift-JIS: １. The standalone screen uses the first card port. */
char MenuCardPortLabel[] = "\x82\x50";
