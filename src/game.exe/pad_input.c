#include "pad.h"

void *memcpy(void *destination, const void *source, unsigned int size);

short GetPadInput(PadInput *input, short port)
{
    unsigned char *axes;
    int buttons;

    if (port & ~(PAD_PORT_COUNT - 1))
        return 0;
    axes = PadPorts[port].packet.axes;
    memcpy(input->axes, axes, sizeof(input->axes));
    buttons = PadPorts[port].packet.buttons;
    if (buttons == PAD_REPORT_DISCONNECTED)
        buttons = 0;
    /* Axes have already been converted to sign/magnitude by ReadPadPorts.
     * Keep digital directions too, even when they oppose the analog direction. */
    if (axes[PAD_MOVEMENT_AXIS_X] & PAD_AXIS_DIRECTION_BIT)
    {
        if (axes[PAD_MOVEMENT_AXIS_X] & PAD_AXIS_SIGN)
            buttons |= PAD_LEFT;
        else
            buttons |= PAD_RIGHT;
    }
    if (axes[PAD_MOVEMENT_AXIS_Y] & PAD_AXIS_DIRECTION_BIT)
    {
        if (axes[PAD_MOVEMENT_AXIS_Y] & PAD_AXIS_SIGN)
            buttons |= PAD_UP;
        else
            buttons |= PAD_DOWN;
    }
    PadPorts[port].packet.buttons = buttons;
    return buttons;
}
