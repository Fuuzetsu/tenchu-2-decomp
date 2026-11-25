#include "trial_menu.h"
#include "file.h"
#include "memory.h"
#include "mission.h"
extern short EffectImagesPending;

/* Graphics and the menu overlay are rebuilt after returning from the editor. */
void LoadTrialMenu(void)
{
    RECT regions[2] = {{960, 0, 64, 256}, {896, 256, 64, 256}};
    InitGraphicsSystem();
    PresentFrame(0);
    ShowMissionLoading(0);
    LoadModule(TrialMenuModulePath);
    ShowMissionLoading(1);
    ShowMissionLoading(2);
    InitTrialMenuResources();
    SetTrialMenuFontRegions(regions);
    ShowMissionLoading(5);
    ShowMissionLoading(6);
    InitTrialMenuPreviews();
    ShowMissionLoading(-1);
}

void InitTrialMenuResources(void)
{
    LoadTrialMenuImages();
    ShowMissionLoading(3);
    SetTrialMenuTextMode(1);
    if (!TrialMenuFontArchive) {
        TrialMenuFontArchive = LoadFile(TrialMenuFontArchivePath);
        SelectTrialMenuFontTable(0);
    }
    UpdateTrialMenuButtonHints(-2, -1, -1);
    ShowMissionLoading(4);
    TrialMenuPageBackground = GetTrialMenuBackground(16);
    EffectImagesPending = 1;
}

void RestoreTrialMenuResources(void)
{
    LoadTrialMenuImages();
    SetTrialMenuTextMode(1);
    if (!TrialMenuFontArchive) {
        TrialMenuFontArchive = LoadFile(TrialMenuFontArchivePath);
        SelectTrialMenuFontTable(0);
    }
    UpdateTrialMenuButtonHints(-2, -1, -1);
    TrialMenuPageBackground = GetTrialMenuBackground(16);
    EffectImagesPending = 1;
}

void FreeTrialMenu(void)
{
    FreeTrialMenuPreviews();
    FreeTrialMenuResources();
}

void FreeTrialMenuResources(void)
{
    UpdateTrialMenuButtonHints(-1, -1, -1);
    if (TrialMenuFontArchive) {
        vfree(TrialMenuFontArchive);
        TrialMenuFontArchive = 0;
        TrialMenuFontRanges = 0;
    }
    SetTrialMenuImageArchive(0);
    DrawTrialMenuFade(0);
}

/* Called by the session dispatcher even though retail performs no work. */
void TrialSessionStartHook(void) {}
void TrialSessionEndHook(void) {}

void LoadTrialMenuImages(void)
{
    SetTrialMenuImageArchive(LoadFile(TrialMenuImageArchivePath));
}
