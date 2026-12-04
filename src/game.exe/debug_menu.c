#include "debug_menu.h"
#include "graphics.h"
#include "pad.h"

int FntPrint(char *format, ...);
int strncmp(const char *first, const char *second, unsigned int size);
char *strncpy(char *destination, const char *source, unsigned int size);

enum {
    DEBUG_MENU_ROWS = 20,
    DEBUG_MENU_INITIAL_ROW_OFFSET = 10,
    DEBUG_MENU_REPEAT_DELAY = 31,
    DEBUG_MENU_REPEAT_RELOAD = 28,
    DEBUG_MENU_ACCEPT = PAD_SPECIAL,
    DEBUG_MENU_CANCEL = PAD_JUMP
};

int DebugMenu(char *title, DebugMenuEntry *entries)
{
    int buttons = 0, repeat = 0;
    int index, selection, top, last, previous;

    FntLoad(960, 256);
    FntOpen(-144, -104, 288, 208, 0, 2048);
    BackgroundRed = BackgroundGreen = BackgroundBlue = 0;
    if (entries) {
        for (last = 0; entries[last].text; last++)
            ;
        for (index = 0; index < DEBUG_MENU_HISTORY_COUNT; index++) {
            if (!strncmp(DebugMenuTitles[index], title, DEBUG_MENU_TITLE_KEY_BYTES))
                break;
        }
        if (index != DEBUG_MENU_HISTORY_COUNT)
            selection = DebugMenuSelections[index];
        else
            selection = 0;
        if (selection >= last)
            selection = last - 1;
        top = selection - DEBUG_MENU_INITIAL_ROW_OFFSET;
        if (top < 0)
            top = 0;
    }
    /* Retail decrements this even when entries is null; the result is
     * unused on that title-only path. */
    last--;
    for (;;) {
        if (buttons == DEBUG_MENU_CANCEL || buttons == DEBUG_MENU_ACCEPT)
            break;
        FntPrint(DebugMenuTitleFormat, title);
        index = 0;
        if (entries) {
            for (; index < DEBUG_MENU_ROWS; index++) {
                if (!entries[top + index].text)
                    goto present;
                FntPrint(DebugMenuRowFormat,
                    top + index == selection ? DebugMenuSelectedPrefix : DebugMenuOtherPrefix,
                    entries[top + index].text);
            }
            if (entries[top + index].text)
                FntPrint(DebugMenuMoreText);
        }
    present:
        PresentFrame(0);
        previous = buttons;
        buttons = ReadPadPorts();
        if (previous) {
            if (previous == buttons)
                repeat++;
            if (repeat < DEBUG_MENU_REPEAT_DELAY)
                continue;
        }
        if (!buttons || !entries)
            continue;
        if (buttons == PAD_DOWN && selection < last)
            selection++;
        else if (buttons == PAD_UP && selection > 0)
            selection--;
        else if (buttons == PAD_RIGHT && selection < last)
            selection = selection < last - DEBUG_MENU_ROWS ? selection + DEBUG_MENU_ROWS : last;
        else if (buttons == PAD_LEFT && selection > 0)
            selection = selection < DEBUG_MENU_ROWS ? 0 : selection - DEBUG_MENU_ROWS;
        if (selection >= top + DEBUG_MENU_ROWS)
            top = selection - (DEBUG_MENU_ROWS - 1);
        else if (selection < top)
            top = selection;
        repeat = previous == buttons ? DEBUG_MENU_REPEAT_RELOAD : 0;
    }
    while (ReadPadPorts())
        VSync(0);
    if (entries) {
        for (index = 0; index < DEBUG_MENU_HISTORY_COUNT; index++) {
            if (!strncmp(DebugMenuTitles[index], title, DEBUG_MENU_TITLE_KEY_BYTES))
                break;
        }
        if (index == DEBUG_MENU_HISTORY_COUNT) {
            index = DebugMenuNextTitle;
            DebugMenuNextTitle = (index + 1) % DEBUG_MENU_HISTORY_COUNT;
        }
        strncpy(DebugMenuTitles[index], title, DEBUG_MENU_TITLE_KEY_BYTES);
        DebugMenuSelections[index] = selection;
    }
    PresentFrame(0);
    if (entries && buttons == DEBUG_MENU_ACCEPT)
        return entries[selection].value;
    return -1;
}
