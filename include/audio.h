#ifndef TENCHU2_AUDIO_H
#define TENCHU2_AUDIO_H

extern short DeathVoiceMode;
extern char DeathMusicPath[];
extern unsigned char DeathMusicTracks[];
extern short SoundEffectLevel, SoundEffectBank, SoundEffectNote, NextSoundVoice;
extern int SoundProgramTicks[16];

void LoadXaArchive(char *path, void *tracks);
void PlayXaTrack(short track);
int PlaySoundEffect(int sound, int parameters);

short SsUtKeyOnV(short voice, short bank, short program, short tone,
                  short note, short fine, short left, short right);
void SsUtAllKeyOff(short mode);

#endif
