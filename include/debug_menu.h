#ifndef TENCHU2_DEBUG_MENU_H
#define TENCHU2_DEBUG_MENU_H

typedef struct DebugMenuEntry {
    int value;
    char *text;
} DebugMenuEntry;

extern char DebugMenuTitleFormat[], DebugMenuRowFormat[];
extern char DebugMenuSelectedPrefix[], DebugMenuOtherPrefix[], DebugMenuMoreText[];
extern char DebugMenuTitles[8][8];
extern int DebugMenuSelections[8], DebugMenuNextTitle;

int DebugMenu(char *title, DebugMenuEntry *entries);

#endif
