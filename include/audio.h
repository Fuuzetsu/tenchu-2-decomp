#ifndef TENCHU2_AUDIO_H
#define TENCHU2_AUDIO_H

extern short DeathVoiceMode;
extern char DeathMusicPath[];
extern unsigned char DeathMusicTracks[];

void LoadXaArchive(char *path, void *tracks);
void PlayXaTrack(short track);

#endif
