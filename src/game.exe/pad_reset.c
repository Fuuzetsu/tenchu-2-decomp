#include "pad.h"

void *memset(void *destination, int value, unsigned int size);

int ResetPadPorts(void)
{
    short port;
    int analog;

    memset(PadPorts, 0, sizeof(PadPorts));
    port = 0;
    while (port < 2)
    {
        VSync(0);
        ReadPadPorts();
        if (PadPorts[port].state == PAD_DISCONNECTED ||
            PadPorts[port].state == PAD_FIND_CTP1 ||
            PadPorts[port].state == PAD_STABLE)
            port++;
    }
    analog = PadPorts[0].packet.id == 0x73;
    if (PadPorts[1].packet.id == 0x73)
        analog |= 0x10;
    return analog;
}
