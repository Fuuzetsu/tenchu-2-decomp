#include "trial_menu.h"

/* These two strings share storage with the card-message catalog. */
extern char TrialMenuNewFileLabel[], TrialMenuOverwriteQuestion[];

char *TrialMenuFileMessages[8] = {
    TrialMenuNewFileLabel,
    /* 消去してよろしいですか？ */
    "\x8f\xc1\x8b\x8e\x82\xb5\x82\xc4\x82\xe6\x82\xeb\x82\xb5\x82\xa2"
    "\x82\xc5\x82\xb7\x82\xa9\x81\x48",
    /* データがありません */
    "\x83\x66\x81\x5b\x83\x5e\x82\xaa\x82\xa0\x82\xe8\x82\xdc\x82\xb9\x82\xf1",
    /* ＊＊＊＊ */
    "\x81\x96\x81\x96\x81\x96\x81\x96",
    /* （壊れています） */
    "\x81\x69\x89\xf3\x82\xea\x82\xc4\x82\xa2\x82\xdc\x82\xb7\x81\x6a",
    TrialMenuOverwriteQuestion,
    0, /* The overwrite prompt has no detail line. */
    /* 証文 */
    "\x8f\xd8\x95\xb6",
};
