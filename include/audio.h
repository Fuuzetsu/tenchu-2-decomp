#ifndef TENCHU2_AUDIO_H
#define TENCHU2_AUDIO_H

#include "cd.h"

typedef struct XaTrack {
    short id;
    unsigned char repeat, channel;
    short start_bcd, end_bcd;
} XaTrack;

enum XaState {
    XA_STOPPED = -1,
    XA_START,
    XA_SEEK,
    XA_WAIT_SEEK,
    XA_WAIT_POSITION,
    XA_PLAYING
};

extern char DeathMusicPath[];
extern unsigned char DeathMusicTracks[];
extern short SoundEffectLevel, SoundEffectBank, SoundEffectNote, NextSoundVoice;
extern int SoundProgramTicks[16];
extern short XaPlaybackState;
extern XaTrack *XaPlayingTrack, *XaTrackTable;
extern CdlLOC XaArchivePosition, XaReadPosition;
extern int XaStartSector, XaEndSector, XaPlaybackOffset;
extern int XaReadResetWord;
extern short AmbientSoundIntervals[], AmbientBaseVoice, AmbientVariantVoice;
extern int AmbientBaseTick;

void LoadXaArchive(char *path, void *tracks);
int PlayXaTrack(short track);
void StopXaTrack(void);
void ResumeXaTrack(void);
void SetXaVolume(short volume);
void SetMasterVolume(short volume);
void UpdateXaPlayback(void);
void UpdateAmbientSound(void);
int PlaySoundEffect(int sound, int parameters);
void SsSetSerialVol(char channel, short left, short right);
void SsSetSerialAttr(char channel, char attribute, char mode);
void SsSetMVol(short left, short right);

short SsUtKeyOnV(short voice, short bank, short program, short tone,
                  short note, short fine, short left, short right);
void SsUtAllKeyOff(short mode);

#endif
