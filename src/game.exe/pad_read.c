#include "pad.h"

void *memset(void *destination, int value, unsigned int size);

short ReadPadPorts(void)
{
    short port;
    short state;
    short index;
    short buttons;
    unsigned short value;
    signed char *axes;

    for (port = 0; port < 2; port++)
    {
        if (PadVibrationTicks[port] > 0 && --PadVibrationTicks[port] <= 0)
            PadPorts[port].actuators[0] = PadPorts[port].actuators[1] = 0;
        PadPorts[port].packet = PadPorts[port + 2].packet;
        value = PadPortNumbers[port];
        state = PadGetState((short)value);
        switch (state)
        {
        case PAD_FIND_PAD:
            PadActuatorsAligned[port] = 0;
            memset(&PadPorts[port], 0, sizeof(PadPort));
            PadPorts[port].state = state;
            break;

        case PAD_DISCONNECTED:
            PadActuatorsAligned[port] = 0;
            PadPorts[port].state = state;
            PadPorts[port].packet.buttons = -1;
            break;

        default:
            PadActuatorsAligned[port] = 0;
            break;

        case PAD_STABLE:
            if (!PadActuatorsAligned[port] || !PadConsumeUpdateFlag())
                PadActuatorsAligned[port] = PadSetActAlign((short)value, PadActuatorAlignment);
        case PAD_FIND_CTP1:
            PadPorts[port].state = state;
        case PAD_REQUEST_INFO:
        case PAD_EXECUTE_COMMAND:
            axes = (signed char *)PadPorts[port].packet.axes;
            if (PadPorts[port].packet.id == 0x73 && state != PAD_FIND_CTP1)
            {
                for (index = 0; index < 4; index++)
                {
                    if ((unsigned char)axes[index] & 0x80)
                        axes[index] = (int)axes[index] - 128;
                    else
                        axes[index] = (127 - axes[index]) | 0x80;
                }
            }
            else
                axes[0] = axes[1] = axes[2] = axes[3] = 0;
            buttons = index = 0;
            value = ~(unsigned short)PadPorts[port].packet.buttons;
            for (; PadButtonMapping[index].physical != 0; index++)
            {
                if (value & (unsigned short)PadButtonMapping[index].physical)
                    buttons |= PadButtonMapping[index].logical;
            }
            PadPorts[port].packet.buttons = buttons != -1 ? buttons : 0;
            break;
        }
    }
    return PadPorts[0].packet.buttons;
}
