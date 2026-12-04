#ifndef TENCHU2_DEBUG_MENU_H
#define TENCHU2_DEBUG_MENU_H

enum {
    DEBUG_MENU_HISTORY_COUNT = 8,
    DEBUG_MENU_TITLE_KEY_BYTES = 8
};

typedef struct DebugMenuEntry {
    int value;
    char *text;
} DebugMenuEntry;

extern char DebugMenuTitleFormat[], DebugMenuRowFormat[];
extern char DebugMenuSelectedPrefix[], DebugMenuOtherPrefix[], DebugMenuMoreText[];
extern char DebugMenuTitles[DEBUG_MENU_HISTORY_COUNT][DEBUG_MENU_TITLE_KEY_BYTES];
extern int DebugMenuSelections[DEBUG_MENU_HISTORY_COUNT], DebugMenuNextTitle;

int DebugMenu(char *title, DebugMenuEntry *entries);

#endif
