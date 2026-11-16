#ifndef TENCHU2_STORY_RESOURCE_H
#define TENCHU2_STORY_RESOURCE_H

#include "story.h"
#include "file.h"

typedef struct StoryScreenEffect {
    short elapsed, kind;
    int position[3], duration, parameters[2];
} StoryScreenEffect;

typedef struct StoryAttachment {
    short actor, weapon;
} StoryAttachment;

typedef struct StoryTextureRegion {
    short x, y, clut_x, clut_y;
} StoryTextureRegion;

typedef struct StoryTextureArchive {
    int count;
    int remap[1]; /* Followed by a count and relative bundle pointers. */
} StoryTextureArchive;

extern char StoryArchiveFormat[], StoryPackFormat[], StoryScriptFormat[];
extern char StoryRootDirectory[], StoryEventDirectory[], StoryObjectDirectory[];
extern char StoryFaceArchiveFormat[], StoryModelFormat[], StoryPictureFormat[];
extern char StoryMusicPath[], StoryHudPath[];
extern char StoryCharacterDirectory[], StorySpriteFormat[], StoryPortraitFormat[];
extern StoryTextureRegion StoryTextureRegions[];
extern short StorySpriteOrigins[4][2];
extern GsSPRITE StorySprites[4];
extern short StoryMapTable[]; /* Interleaved event and map identities. */
extern unsigned char StoryCaptionPalette[32];
extern XaTrack StoryAudioTracks[];
extern short StoryExitFrame, StoryNextSequenceKind, StoryPicture;
extern unsigned char *StoryCaptionCursor;
extern short *StoryPortraitList;
extern StoryScreenEffect StoryFade, StoryTint, StoryWarp;
extern unsigned char StoryPortraitStates[8];
extern PointerBundle *StoryFaceArchives[32];
extern short StoryFaceOwners[294];
extern void *StoryVisuals[294];
extern short StoryPortraitSlot, StoryCharacterTextureSlot, StorySpriteSlot;
extern short StoryTextureModels[6], StoryCostumeModels[];
extern char *StoryCharacterNames[], *StoryObjectNames[];
extern void *StoryPictures[8];

void LoadStoryScript(int resource);
void InitStoryScene(void);
void FreeStoryScene(void);
int LookupStoryMap(short resource);
void LoadStoryTextureArchive(char *path);
int UploadStoryTextureArchive(void *data);
ModelHeader *LoadStoryCharacter(short mode, char *name);
ModelHeader *LoadStoryObject(char *name, int mode);
GsSPRITE *LoadStorySprite(char *name, short scale);
ModelHeader *LoadStoryClothing(char *name);
ModelInstance *SetStoryClothingTexture(ModelInstance *model, int identity);
int LoadStoryPortrait(char *name);

#endif
