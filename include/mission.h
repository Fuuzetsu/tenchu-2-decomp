#ifndef TENCHU2_MISSION_H
#define TENCHU2_MISSION_H

#include "actor_control.h"
#include "sequence.h"

extern Actor *MissionTargets[3];
extern char MissionDataModulePath[], MissionWeaponArchivePath[];
extern char MissionPackFormat[], MissionPackDirectory[], PauseImagePath[];
extern char MissionFailureImageFormat[];
extern char MissionLoadingImagePath[];
extern unsigned long *MissionLoadingImage;
extern unsigned char MissionPackPrefixes[];
extern char MissionMusicPath[], MissionMusicTracks[];
extern char TatsumaruLateModel[], TatsumaruMapTwelveModel[];
extern char RikimaruArmoredModel[], AyameArmoredModel[];
extern char TatsumaruArmoredMapTwelveModel[], TatsumaruArmoredModel[];
extern StealthEvent TatsumaruMapTwelveStealthEvents[];
extern PadButtonMap GamePadButtonMapping1[], GamePadButtonMapping2[], GamePadButtonMapping3[];
extern short PauseHealingCommand[11], PausePowerCommand[26];
extern short MissionMusicRadar;

void ShowMissionLoading(short step);
void LoadMissionSound(short character, short map);
void InitMissionEquipment(void);
short SelectMissionEquipment(void);
void UpdateMissionEquipment(short drawing);
void InitMissionItems(void);
void FreeMissionItems(void);
void LoadMissionActors(short character, short map);
int DrawMissionMap(Actor *actor);

#endif
