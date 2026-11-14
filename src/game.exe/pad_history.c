#include "pad.h"

void *memset(void *destination, int value, unsigned int size);

short UpdatePadHistory(PadInput *input, short buttons)
{
    short index;

    if (input->buttons != buttons && buttons != 0)
    {
        for (index = 6; index > 0; index--)
            input->history[index] = input->history[index - 1];
        input->history_age = 0;
        input->history[0] = buttons;
    }
    else
    {
        if (++input->history_age == 8)
            memset(input->history, 0, sizeof(input->history));
    }
    input->previous = input->buttons;
    input->buttons = buttons;
    return buttons;
}

short GetCommand(PadInput *input)
{
    PadCommand *command;
    short index;

    if (input->history[0] == 0)
        return -1;
    for (command = PadCommands; command->command != -1; command++)
    {
        for (index = 0; command->buttons[index] != 0;)
        {
            if (input->history[index] != command->buttons[index])
                break;
            if (++index >= 7)
                break;
        }
        if (index == 7 || command->buttons[index] == 0)
        {
            input->history[0] = 0;
            return command->command;
        }
    }
    return -1;
}

short SetCommand(PadInput *input, short id)
{
    PadCommand *command;
    short index;

    for (command = PadCommands; command->command != -1; command++)
    {
        if (command->command == id)
        {
            for (index = 0; index < 7; index++)
            {
                if (command->buttons[index] == 0)
                    break;
            }
            while (--index >= 0)
            {
                UpdatePadHistory(input, 0);
                UpdatePadHistory(input, command->buttons[index]);
            }
            break;
        }
    }
    return input->buttons;
}
