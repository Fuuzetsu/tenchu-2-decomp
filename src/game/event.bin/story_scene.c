#include "story_resource.h"
#include "audio.h"
#include "camera.h"
#include "effect.h"
#include "hud.h"
#include "mission.h"
#include "terrain.h"

void InitStoryScene(void)
{
    ShowMissionLoading(0);
    LoadXaArchive(StoryMusicPath, StoryAudioTracks);
    LoadMissionSound(SOUND_BANK_UNLOAD, CurrentResource);
    ShowMissionLoading(1);
    LoadTimBundle(LoadFile(StoryHudPath));
    ShowMissionLoading(2);
    InitCamera(0);
    ShowMissionLoading(3);
    CurrentMap = LookupStoryMap(CurrentResource);
    LoadMapTextures(CurrentMap);
    ShowMissionLoading(4);
    LoadStoryScript(CurrentResource);
    ShowMissionLoading(5);
    InitEffects(CurrentMap);
    ShowMissionLoading(6);
    InitHud();
    ShowMissionLoading(7);
    InitTerrain(CurrentMap);
    ShowMissionLoading(8);
    LoadStoryMap(CurrentMap);
    ShowMissionLoading(-1);
    CameraActor = 0;
    InitMapEffects(CurrentMap);
    PlayerActor = 0;
}
