#include "trial_menu.h"

void *memcpy(void *destination, const void *source, unsigned int count);
char *strcpy(char *destination, const char *source);
char *strcat(char *destination, const char *source);

void PrepareTrialMissionTitle(void)
{
    char title[64];

    memcpy(title, TrialEditorMissionData.title, 32);
    title[32] = 0;
    TrimTrialMenuSpaces(title, 32);
    memcpy(TrialEditorMissionData.title, title, 32);
    if (!TrialEditorMissionData.title[0]) {
        strcpy(title, TrialMenuMapNames[TrialEditorMissionData.header.map]);
        if (TrialEditorMissionData.author[0]) {
            strcat(title, TrialMissionAuthorOpen);
            strcat(title, TrialEditorMissionData.author);
            strcat(title, TrialMissionAuthorClose);
        }
        memcpy(TrialEditorMissionData.title, title, 32);
    }
    CopyTrialMissionCardTitle(&TrialEditorMissionData);
}
