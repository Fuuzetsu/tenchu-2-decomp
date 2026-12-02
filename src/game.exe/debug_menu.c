#include "debug_menu.h"
#include "graphics.h"
#include "pad.h"

int FntPrint(char *format, ...);
int strncmp(const char *first, const char *second, unsigned int size);
char *strncpy(char *destination, const char *source, unsigned int size);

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
        for (index = 0; index < 8; index++) {
            if (!strncmp(DebugMenuTitles[index], title, 8))
                break;
        }
        if (index != 8)
            selection = DebugMenuSelections[index];
        else
            selection = 0;
        if (selection >= last)
            selection = last - 1;
        top = selection - 10;
        if (top < 0)
            top = 0;
    }
    /* Retail decrements this even when entries is null; the result is
     * unused on that title-only path. */
    last--;
    for (;;) {
        if (buttons == 0x4000 || buttons == 0x2000)
            break;
        FntPrint(DebugMenuTitleFormat, title);
        index = 0;
        if (entries) {
            for (; index < 20; index++) {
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
            if (repeat < 31)
                continue;
        }
        if (!buttons || !entries)
            continue;
        if (buttons == PAD_DOWN && selection < last)
            selection++;
        else if (buttons == PAD_UP && selection > 0)
            selection--;
        else if (buttons == PAD_RIGHT && selection < last)
            selection = selection < last - 20 ? selection + 20 : last;
        else if (buttons == PAD_LEFT && selection > 0)
            selection = selection < 20 ? 0 : selection - 20;
        if (selection >= top + 20)
            top = selection - 19;
        else if (selection < top)
            top = selection;
        repeat = previous == buttons ? 28 : 0;
    }
    while (ReadPadPorts())
        VSync(0);
    if (entries) {
        for (index = 0; index < 8; index++) {
            if (!strncmp(DebugMenuTitles[index], title, 8))
                break;
        }
        if (index == 8) {
            index = DebugMenuNextTitle;
            DebugMenuNextTitle = (index + 1) % 8;
        }
        strncpy(DebugMenuTitles[index], title, 8);
        DebugMenuSelections[index] = selection;
    }
    PresentFrame(0);
    if (entries && buttons == 0x2000)
        return entries[selection].value;
    return -1;
}
