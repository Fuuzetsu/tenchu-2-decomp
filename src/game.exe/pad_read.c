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

    for (port = 0; port < PAD_PORT_COUNT; port++)
    {
        if (PadVibrationTicks[port] > 0 && --PadVibrationTicks[port] <= 0)
            PadPorts[port].actuators[0] = PadPorts[port].actuators[1] = 0;
        PadPorts[port].packet = PadPorts[port + PAD_RAW_PACKET_BASE].packet;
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
            PadPorts[port].packet.buttons = PAD_REPORT_DISCONNECTED;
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
            if (PadPorts[port].packet.id == PAD_ANALOG_PACKET_ID && state != PAD_FIND_CTP1)
            {
                /* Convert the unsigned-centered report to sign/magnitude.
                 * Raw 127 and 128 retain negative and positive zero. */
                for (index = 0; index < PAD_AXIS_COUNT; index++)
                {
                    if ((unsigned char)axes[index] & PAD_AXIS_SIGN)
                        axes[index] = (int)axes[index] - PAD_AXIS_SIGN;
                    else
                        axes[index] = (PAD_AXIS_MAGNITUDE_MASK - axes[index]) | PAD_AXIS_SIGN;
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
            /* Reserve the disconnected marker even if every mapped bit is set. */
            PadPorts[port].packet.buttons = buttons != PAD_REPORT_DISCONNECTED ? buttons : 0;
            break;
        }
    }
    return PadPorts[0].packet.buttons;
}
