#include "trial_menu.h"

void *memcpy(void *destination, const void *source, unsigned int count);
char *strcat(char *destination, const char *source);
int strcmp(const char *left, const char *right);
int sprintf(char *destination, const char *format, ...);

void MakeTrialMissionFileName(char *destination)
{
    char number[8];
    int i;

    InitMenuCardFileHeader(&TrialEditorMissionData.header.card, 0);
    TrialEditorMissionData.header.file_id = ((TrialEditorMissionData.header.map << 12)
        + ((short)TrialEditorMissionData.header.flags << 8)
        + (TrialEditorMissionData.header.character_option << 4)
        + TrialEditorMissionData.header.time_limit_seconds
        + (((unsigned char)TrialEditorMissionData.title[0] << 12)
           + ((unsigned char)TrialEditorMissionData.title[2] << 8)
           + ((unsigned char)TrialEditorMissionData.author[0] << 4)
           + (unsigned char)TrialEditorMissionData.author[2])) & 0xffff;
    for (;;) {
        sprintf(number, TrialMissionFileIdFormat, TrialEditorMissionData.header.file_id);
        memcpy(destination, TrialMissionFilePrefix, sizeof(TrialMissionFilePrefix));
        strcat(destination, number);
        for (i = 0; i < MenuCardDirectoryCounts[MenuCardPort]; i++)
            if (!strcmp(destination, MenuCardDirectory[MenuCardPort][i].name))
                break;
        if (i >= MenuCardDirectoryCounts[MenuCardPort])
            break;
        /* Only the initial ID is narrowed; collisions increment the full word. */
        TrialEditorMissionData.header.file_id++;
    }
}
