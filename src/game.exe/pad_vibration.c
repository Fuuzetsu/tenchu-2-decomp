#include "pad.h"

short SetPadVibration(short port, unsigned char small, unsigned char large, short ticks)
{
    short previous;

    if (VibrationDisabled)
        return -1;
    previous = PadVibrationTicks[port];
    PadVibrationTicks[port] = ticks;
    PadPorts[port].actuators[0] = small;
    PadPorts[port].actuators[1] = large;
    return previous;
}

int ResetPadActuators(void)
{
    PadActuatorsAligned[0] = 0;
    PadActuatorsAligned[1] = 0;
    return 0;
}
