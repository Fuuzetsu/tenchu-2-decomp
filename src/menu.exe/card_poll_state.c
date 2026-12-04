#include "menu_card.h"

/* The retained request port starts at one even in the first-port dialogs. */
int MenuCardActiveOperation = MENU_CARD_OP_NONE;
int MenuCardPort = 1;
int MenuCardLastPort = 0;
int MenuCardOperation = MENU_CARD_OP_NONE;
void (*MenuCardCompletionCallback)(void) = 0;
int MenuCardActivePort = 0;
int MenuCardExplicitCheck = 0;
int MenuCardScanPort = 0;
int MenuCardIdleTicks = 0;
