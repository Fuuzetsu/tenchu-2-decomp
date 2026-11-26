#include "trial_menu.h"

/* Shift-JIS labels in the original menu-index order. */
extern char TrialMenuStealthLabel[];

char *TrialMenuObjectiveNames[] = {
    "\x93\x9e\x92\x42", /* 到達 */
    "\x88\xc3\x8e\x45", /* 暗殺 */
    "\x91\x53\x96\xc5", /* 全滅 */
    "\x8c\xec\x89\x71", /* 護衛 */
    "\x95\xdb\x8c\xec", /* 保護 */
    "\x92\xb3\x95\xf1", /* 諜報 */
    "\x89\xf1\x8e\xfb", /* 回収 */
    TrialMenuStealthLabel /* The adjacent stealth label shares its original storage. */
};
