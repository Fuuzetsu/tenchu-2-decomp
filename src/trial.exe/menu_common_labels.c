#include "trial_menu.h"

/* The copy label shares the card-message catalog's existing literal. */
extern char TrialMenuCopyLabel[];

/* Shift-JIS labels in their retained order. The old confirmation and stealth
 * table bindings point at entries 6 and 9. Unused action/caption entries stay.
 * MENU and SAVE also retain this table and its literals, without recovered
 * callers of the table in either host. */
char *TrialMenuCommonLabels[TRIAL_MENU_LABEL_COUNT] = {
    "\x82\xc8\x82\xb5", /* なし */
    "\x95\xd2\x8f\x57", /* 編集 */
    "\x8f\xc1\x8b\x8e", /* 消去 */
    "\x8d\xed\x8f\x9c", /* 削除 */
    TrialMenuCopyLabel,   /* 複写 */
    "\x83\x4c\x83\x83\x83\x93\x83\x5a\x83\x8b", /* キャンセル */
    "\x82\xe6\x82\xeb\x82\xb5\x82\xa2\x82\xc5\x82\xb7\x82\xa9\x81\x48", /* よろしいですか？ */
    "\x89\x42\x96\xa7", /* 隠密; also addressed as TrialMenuStealthLabel. */
    "\x8d\x8f\x8c\xc0", /* 刻限 */
    "\x82\xa0\x82\xe8", /* あり */
    "\x82\xc8\x82\xb5", /* なし; shares the first entry's literal. */
};
