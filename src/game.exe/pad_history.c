#include "pad.h"

void *memset(void *destination, int value, unsigned int size);

short UpdatePadHistory(PadInput *input, short buttons)
{
    short index;

    /* Releases do not enter history, but allow the next repeated press to do so. */
    if (input->buttons != buttons && buttons != 0)
    {
        for (index = PAD_COMMAND_INPUT_COUNT - 1; index > 0; index--)
            input->history[index] = input->history[index - 1];
        input->history_age = 0;
        input->history[0] = buttons;
    }
    else
    {
        /* This is an exact age test, not saturation; clearing keeps the age. */
        if (++input->history_age == PAD_HISTORY_EXPIRE_TICKS)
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
        return PAD_COMMAND_NONE;
    for (command = PadCommands; command->command != PAD_COMMAND_NONE; command++)
    {
        for (index = 0; command->buttons[index] != PAD_COMMAND_INPUT_END;)
        {
            if (input->history[index] != command->buttons[index])
                break;
            if (++index >= PAD_COMMAND_INPUT_COUNT)
                break;
        }
        if (index == PAD_COMMAND_INPUT_COUNT || command->buttons[index] == PAD_COMMAND_INPUT_END)
        {
            /* First matching record wins; only the newest history slot clears. */
            input->history[0] = 0;
            return command->command;
        }
    }
    return PAD_COMMAND_NONE;
}

short SetCommand(PadInput *input, short id)
{
    PadCommand *command;
    short index;

    for (command = PadCommands; command->command != PAD_COMMAND_NONE; command++)
    {
        if (command->command == id)
        {
            for (index = 0; index < PAD_COMMAND_INPUT_COUNT; index++)
            {
                if (command->buttons[index] == PAD_COMMAND_INPUT_END)
                    break;
            }
            /* Inject oldest first, with releases so equal consecutive masks
             * still become separate history entries. */
            while (--index >= 0)
            {
                UpdatePadHistory(input, 0);
                UpdatePadHistory(input, command->buttons[index]);
            }
            break;
        }
    }
    /* An absent command or empty sequence retains the current button state. */
    return input->buttons;
}
