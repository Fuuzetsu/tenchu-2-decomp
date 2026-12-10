#ifndef TENCHU2_AUDIO_H
#define TENCHU2_AUDIO_H

#include "cd.h"

typedef struct VabHdr {
    int form, ver, id;
    unsigned int fsize;
    unsigned short reserved0, ps, ts, vs;
    unsigned char mvol, pan, attr1, attr2;
    unsigned int reserved1;
} VabHdr;

enum {
    VAB_FIXED_METADATA_SIZE = 0xa20,
    VAB_TONE_BYTES_PER_PROGRAM = 512,
    SPU_DECODE_CHANNEL_SAMPLES = 512,
    SPU_DECODE_CD_ONLY = 5
};

/* PsyQ transfer-buffer layout. CD-only reads leave the voice channels unused. */
typedef struct SpuDecodedData {
    short cd_left[SPU_DECODE_CHANNEL_SAMPLES];
    short cd_right[SPU_DECODE_CHANNEL_SAMPLES];
    short voice1[SPU_DECODE_CHANNEL_SAMPLES];
    short voice3[SPU_DECODE_CHANNEL_SAMPLES];
} SpuDecodedData;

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

/* Ambient playback temporarily uses voices 0..3. Effects rotate through 4..23. */
enum {
    SOUND_PROGRAM_COUNT = 16,
    SOUND_PROGRAM_SHIFT = 4,
    SOUND_TONE_MASK = 15,
    SOUND_MAX_VOLUME = 127,
    SOUND_VOLUME_SHIFT = 7,
    SOUND_PAN_SHIFT = 8,
    SOUND_PAN_LEFT_HALF = 2048,
    SOUND_SINE_SHIFT = 12,
    SOUND_DEFAULT_NOTE = 36,
    SOUND_FIRST_EFFECT_VOICE = 4,
    SOUND_EFFECT_VOICE_COUNT = 20,
    SOUND_EFFECT_VOICE_LIMIT = SOUND_FIRST_EFFECT_VOICE + SOUND_EFFECT_VOICE_COUNT
};

/* Both bank loaders unload for any negative selector. LoadMissionSound also
 * accepts the special menu-bank character value. */
enum {
    SOUND_BANK_UNLOAD = -1,
    SOUND_BANK_MENU_CHARACTER = 255
};

/* Feedback cue indices used by menu/editor callers. The caller still selects
 * the sound bank; these names do not identify samples in other banks.
 * Both cursor cues serve selections/settings; keep each caller's choice. */
enum MenuSoundCue {
    MENU_SOUND_CONFIRM = 2,
    MENU_SOUND_CANCEL = 3,
    MENU_SOUND_CURSOR = 4,
    MENU_SOUND_CURSOR_ALT = 5,
    MENU_SOUND_REJECT = 6,
    MENU_SOUND_EDIT = 7
};

/* PsyQ serial-input attributes used by the game's XA mixer. */
#define SS_SERIAL_A 0
#define SS_MIX 0
#define SS_SON 1

extern char DeathMusicPath[];
extern XaTrack MissionMusicTracks[20];
extern short SoundEffectLevel, SoundEffectBank, SoundEffectNote, NextSoundVoice;
extern int SoundProgramTicks[SOUND_PROGRAM_COUNT];
extern short XaPlaybackState;
extern XaTrack *XaPlayingTrack, *XaTrackTable;
extern CdlLOC XaArchivePosition, XaReadPosition;
extern int XaStartSector, XaEndSector, XaPlaybackOffset;
extern int XaReadResetWord;
extern short AmbientSoundIntervals[24], AmbientBaseVoice, AmbientVariantVoice;
extern int AmbientBaseTick;
extern VabHdr *SoundBankData;
extern unsigned char SoundBankPrefixes[];
extern char MenuSoundBankFormat[], MenuSoundBankDirectory[];
extern char MissionSoundBankFormat[], MissionSoundBankDirectory[];
extern char NoSoundBankBufferMessage[];
extern SpuDecodedData XaDecodedSamples;

void InitAudioSystem(void);
void ShutdownAudioSystem(void);
void LoadMissionSound(short character, short map);
void SetSoundEffectVolume(short volume);
void SetSoundReverb(short volume);
void LoadXaArchive(char *path, XaTrack *tracks);
int PlayXaTrack(short track);
void StopXaTrack(void);
void ResumeXaTrack(void);
void SetXaVolume(short volume);
void SetMasterVolume(short volume);
void UpdateXaPlayback(void);
short GetXaSignalLevel(void);
void UpdateAmbientSound(void);
/* sound packs a program/tone pair; volume_and_pan packs a 7-bit level below
 * an angle starting at bit 8. The caller's signed angle is retained. */
int PlaySoundEffect(int sound, int volume_and_pan);
void SsSetSerialVol(char channel, short left, short right);
void SsSetSerialAttr(char channel, char attribute, char mode);
void SsSetMVol(short left, short right);
void SsSetRVol(short left, short right);
void SsInit(void);
void SsSetTickMode(long mode);
void SsSetStereo(void);
void SsSetMono(void);
void SsStart(void);
void SsEnd(void);
void SsQuit(void);
short SsUtSetReverbType(short type);
void SsUtSetReverbDepth(short left, short right);
void SsUtReverbOff(void);
void SsUtReverbOn(void);
void SsVabClose(short bank);
short SsVabOpenHead(unsigned char *header, short bank);
short SsVabTransBody(unsigned char *body, short bank);
short SsVabTransCompleted(short mode);
long SpuReadDecodedData(SpuDecodedData *decoded, long flag);

short SsUtKeyOnV(short voice, short bank, short program, short tone,
                  short note, short fine, short left, short right);
void SsUtAllKeyOff(short mode);

#endif
