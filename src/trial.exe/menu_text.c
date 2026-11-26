#include "trial_menu.h"

/* Menu names use two-byte character cells; 81 40 is the full-width space. */
void TrimTrialMenuSpaces(char *text, int capacity)
{
    int length, end;

    for (length = 0; length < capacity; length++)
        if (!text[length])
            break;
    end = length - 2;
    for (; length < capacity; length++)
        text[length] = 0;
    for (; end >= 0; end -= 2) {
        if (text[end] != 0x81 || text[end + 1] != 0x40)
            break;
        text[end] = text[end + 1] = 0;
    }
}

int GetTrialMenuTextEnd(char *text, int capacity)
{
    int end;

    for (end = 0; end < capacity; end++)
        if (!text[end])
            break;
    for (end -= 2; end >= 0; end -= 2)
        if ((text[end] != 0x81 && text[end] != 0) || text[end + 1] != 0x40)
            break;
    end += 2;
    if (end >= capacity)
        end = capacity - 2;
    return end;
}
