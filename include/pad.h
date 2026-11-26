#ifndef TENCHU2_PAD_H
#define TENCHU2_PAD_H

enum PadConnectionState {
    PAD_DISCONNECTED = 0,
    PAD_FIND_PAD = 1,
    PAD_FIND_CTP1 = 2,
    PAD_FIND_CTP2 = 3,
    PAD_REQUEST_INFO = 4,
    PAD_EXECUTE_COMMAND = 5,
    PAD_STABLE = 6,
    PAD_ERROR = 7
};

enum PadDirection {
    PAD_UP = 0x10,
    PAD_RIGHT = 0x20,
    PAD_DOWN = 0x40,
    PAD_LEFT = 0x80,
    PAD_HORIZONTAL = PAD_RIGHT | PAD_LEFT,
    PAD_DIRECTIONS = PAD_UP | PAD_RIGHT | PAD_DOWN | PAD_LEFT
};

typedef struct PadPacket {
    unsigned char status;
    unsigned char id;
    short buttons;
    unsigned char axes[4];
    unsigned char remaining[26];
} PadPacket;

typedef struct PadPort {
    short state;
    PadPacket packet;
    unsigned char actuators[2];
} PadPort;

typedef struct PadInput {
    short buttons;
    short previous;
    short history_age;
    short unknown06;
    unsigned char axes[4];
    short history[7];
} PadInput;

typedef struct PadCommand {
    short command;
    short buttons[7];
} PadCommand;

typedef struct PadButtonMap {
    short physical;
    short logical;
} PadButtonMap;

extern PadPort PadPorts[4];
extern short PadPortNumbers[2];
extern short PadVibrationTicks[2];
extern unsigned char PadActuatorsAligned[2];
extern unsigned char PadActuatorAlignment[6];
extern unsigned char SavedPadMode;
extern unsigned char VibrationDisabled;
extern PadButtonMap *PadButtonMapping;
extern PadButtonMap GamePadButtonMapping[];
extern PadCommand *PadCommands;

void PadInitDirect(unsigned char *buffer0, unsigned char *buffer1);
void PadStartCom(void);
void PadStopCom(void);
int PadGetState(int port);
int PadSetAct(int port, unsigned char *actuators, int length);
int PadSetActAlign(int port, unsigned char *alignment);
int PadSetMainMode(int port, int mode, int lock);
int PadInfoMode(int port, int mode, int index);
int PadConsumeUpdateFlag(void);
int VSync(int mode);

void InitPadControl(void);
void StopPadControl(void);
short ReadPadPorts(void);
int ResetPadPorts(void);
short GetPadInput(PadInput *input, short port);
short UpdatePadHistory(PadInput *input, short buttons);
short GetCommand(PadInput *input);
short SetCommand(PadInput *input, short command);
short SetPadVibration(short port, unsigned char small, short large, short ticks);
int ResetPadActuators(void);

#endif
