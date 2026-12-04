#include "pad.h"

short PadPortNumbers[2] = {0, 0x10};
short PadVibrationTicks[2] = {-1, -1};
unsigned char PadActuatorsAligned[2] = {0, 0};
PadButtonMap *PadButtonMapping = GamePadButtonMapping;
unsigned char PadActuatorAlignment[6] = {0, 1, 255, 255, 255, 255};
