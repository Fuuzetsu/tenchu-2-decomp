#include "pad.h"

void *memset(void *destination, int value, unsigned int size);

int ResetPadPorts(void)
{
    short port;
    int analog;

    memset(PadPorts, 0, sizeof(PadPorts));
    port = 0;
    while (port < PAD_PORT_COUNT)
    {
        VSync(0);
        ReadPadPorts();
        if (PadPorts[port].state == PAD_DISCONNECTED ||
            PadPorts[port].state == PAD_FIND_CTP1 ||
            PadPorts[port].state == PAD_STABLE)
            port++;
    }
    analog = PadPorts[0].packet.id == PAD_ANALOG_PACKET_ID;
    if (PadPorts[1].packet.id == PAD_ANALOG_PACKET_ID)
        analog |= 0x10;
    return analog;
}
