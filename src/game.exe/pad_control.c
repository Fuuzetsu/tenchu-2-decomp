#include "pad.h"
#include "system.h"

void InitPadControl(void)
{
    short state;

    PadInitDirect((unsigned char *)&PadPorts[PAD_RAW_PACKET_BASE].packet,
                  (unsigned char *)&PadPorts[PAD_RAW_PACKET_BASE + 1].packet);
    PadSetAct(PadPortNumbers[0], PadPorts[0].actuators, PAD_ACTUATOR_COUNT);
    PadSetAct(PadPortNumbers[1], PadPorts[1].actuators, PAD_ACTUATOR_COUNT);
    PadStartCom();
    ResetPadPorts();
    RegisterCleanupCallback(StopPadControl);
    do
    {
        state = PadGetState(0);
        switch (state)
        {
        case PAD_FIND_PAD:
        case PAD_REQUEST_INFO:
        case PAD_EXECUTE_COMMAND:
            break;
        default:
            return;
        case PAD_STABLE:
            if (PadSetMainMode(0, SavedPadMode, 0))
                return;
            break;
        }
    } while (1);
}

void StopPadControl(void)
{
    short waiting = 1;
    short state;

    do
    {
        state = PadGetState(0);
        switch (state)
        {
        case PAD_FIND_PAD:
        case PAD_REQUEST_INFO:
        case PAD_EXECUTE_COMMAND:
            break;
        default:
            waiting = 0;
            break;
        case PAD_STABLE:
            SavedPadMode = PadInfoMode(0, PAD_INFO_CURRENT_OFFSET, 0);
            waiting = 0;
            break;
        }
    } while (waiting);
    ResetPadPorts();
    PadStopCom();
}
