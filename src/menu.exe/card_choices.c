#include "menu_card.h"

/* Shift-JIS: いいえ / はい. Storage order differs from selection order. */
char MenuCardNoText[] = "\x82\xa2\x82\xa2\x82\xa6";
char MenuCardYesText[] = "\x82\xcd\x82\xa2";
char *MenuCardChoices[] = {MenuCardYesText, MenuCardNoText};
