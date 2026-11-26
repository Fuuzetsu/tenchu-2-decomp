#include "file.h"
#include "menu.h"

unsigned int strlen(const char *text);
char *strtok(char *text, const char *delimiters);
int atoi(const char *text);

void LoadMenuStageNames(void)
{
    char *line;
    /* Retained until the next '#' line; no initial value or capacity check. */
    int stage;

    MenuStageText = LoadFile(MenuStageTextPath);
    MenuStageCount = 0;
    line = strtok(MenuStageText, MenuStageLineDelimiter);
    while (line) {
        /* Newlines delimit tokens; the original drops their last byte without
         * checking that it is a carriage return. */
        line[strlen(line) - 1] = 0;
        if (line[0] == '#') {
            stage = atoi(line + 1);
            line[0] = 0;
        }
        if (line[0]) {
            MenuStageNames[MenuStageCount] = line;
            MenuStageIds[MenuStageCount] = stage;
            MenuStageCount++;
        }
        line = strtok(0, MenuStageLineDelimiter);
    }
    MenuStageIds[MenuStageCount] = -1;
}
