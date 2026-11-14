#include "pad.h"

void *memcpy(void *destination, const void *source, unsigned int size);

short GetPadInput(PadInput *input, short port)
{
    unsigned char *axes;
    int buttons;

    if (port & ~1)
        return 0;
    axes = PadPorts[port].packet.axes;
    memcpy(input->axes, axes, 4);
    buttons = PadPorts[port].packet.buttons;
    if (buttons == -1)
        buttons = 0;
    if (axes[2] & 0x40)
    {
        if (axes[2] & 0x80)
            buttons |= PAD_LEFT;
        else
            buttons |= PAD_RIGHT;
    }
    if (axes[3] & 0x40)
    {
        if (axes[3] & 0x80)
            buttons |= PAD_UP;
        else
            buttons |= PAD_DOWN;
    }
    PadPorts[port].packet.buttons = buttons;
    return buttons;
}
