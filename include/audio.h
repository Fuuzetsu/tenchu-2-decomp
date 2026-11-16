#ifndef TENCHU2_AUDIO_H
#define TENCHU2_AUDIO_H

extern char DeathMusicPath[];
extern unsigned char DeathMusicTracks[];
extern short SoundEffectLevel, SoundEffectBank, SoundEffectNote, NextSoundVoice;
extern int SoundProgramTicks[16];
extern short XaPlaybackState;
extern void *XaPlayingTrack;
extern short AmbientSoundIntervals[], AmbientBaseVoice, AmbientVariantVoice;
extern int AmbientBaseTick;

void LoadXaArchive(char *path, void *tracks);
void PlayXaTrack(short track);
void StopXaTrack(void);
void ResumeXaTrack(void);
void SetXaVolume(short volume);
void SetMasterVolume(short volume);
void UpdateXaPlayback(void);
void UpdateAmbientSound(void);
int PlaySoundEffect(int sound, int parameters);
void SsSetSerialVol(char channel, short left, short right);

short SsUtKeyOnV(short voice, short bank, short program, short tone,
                  short note, short fine, short left, short right);
void SsUtAllKeyOff(short mode);

#endif
