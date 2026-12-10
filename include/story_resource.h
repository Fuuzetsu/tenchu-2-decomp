#ifndef TENCHU2_STORY_RESOURCE_H
#define TENCHU2_STORY_RESOURCE_H

#include "story.h"
#include "file.h"

/* EVT model IDs use their own resource catalog, distinct from ActorKind.
 * Variant names retain the resource spelling; no costume description is assumed. */
enum StoryModelId {
    STORY_MODEL_AYAME = 0,
    STORY_MODEL_AYAMEA,
    STORY_MODEL_RIKI2,
    STORY_MODEL_RIKIA,
    STORY_MODEL_RIKIA2,
    STORY_MODEL_RIKIMARU,
    STORY_MODEL_TATU2,
    STORY_MODEL_TATU2_M,
    STORY_MODEL_TATUA,
    STORY_MODEL_TATUA_M,
    STORY_MODEL_TATUMARU,
    STORY_MODEL_RIKI3,
    STORY_MODEL_RIKIA3,
    STORY_COSTUME_MODEL_COUNT,
    STORY_MODEL_HORSE = 32,
    STORY_MODEL_HORSE2 = 33,
    STORY_MODEL_NINKEN = 72,
    STORY_MODEL_NINNBATO = 73,
    STORY_MODEL_ONB_KIKU = 75,
    STORY_CHARACTER_MODEL_COUNT = 106,
    STORY_SCENE_OBJECT_MODEL_START = 232,
    STORY_SPRITE_MODEL_START = 285,
    STORY_MODEL_FIRE_SPRITE = 286,
    STORY_MODEL_HOTARU_SPRITE = 287,
    STORY_MODEL_ISARIBI_SPRITE = 288,
    STORY_CLOTHING_MODEL_START = 290,
    STORY_MODEL_COUNT = 294,
    STORY_OBJECT_MODEL_COUNT = STORY_MODEL_COUNT - STORY_CHARACTER_MODEL_COUNT
};

/* Negative modes load the costume texture archive before loading the model.
 * The loader maps -1 to fixed placement and every smaller value to remapping;
 * any nonzero nonnegative mode also remaps the model's texture coordinates. */
enum StoryCharacterTextureMode {
    STORY_CHARACTER_TEXTURE_LOAD_REMAP = -2,
    STORY_CHARACTER_TEXTURE_LOAD_FIXED = -1,
    STORY_CHARACTER_TEXTURE_FIXED = 0,
    STORY_CHARACTER_TEXTURE_REMAP = 4
};

enum StoryObjectTextureMode {
    STORY_OBJECT_REUSE_TEXTURE = 0,
    STORY_OBJECT_LOAD_TEXTURE = 1
};

typedef struct StoryScreenEffect {
    /* Only elapsed, kind and duration are used by the presentation controllers. */
    short elapsed, kind;
    int position[3], duration, parameters[2];
} StoryScreenEffect;

/* Other active screen kinds retain the corresponding StoryCommandKind value. */
enum StoryScreenKind {
    STORY_SCREEN_NONE = 0,
    STORY_SCREEN_CLEAR = 10
};

typedef struct StoryAttachment {
    short actor, weapon;
} StoryAttachment;

typedef struct StoryTextureRegion {
    short x, y, clut_x, clut_y;
} StoryTextureRegion;

/* Clothing slot six reads the first two sprite origins as a texture region.
 * Keep both views in one allocation, including their original adjacency. */
typedef struct StoryTextureLayout {
    StoryTextureRegion characters[STORY_CHARACTER_TEXTURE_SLOTS];
    short sprites[STORY_SPRITE_SLOTS][2];
} StoryTextureLayout;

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
extern short StorySpriteOrigins[STORY_SPRITE_SLOTS][2];
extern StoryTextureLayout StoryTextureData;
extern GsSPRITE StorySprites[STORY_SPRITE_SLOTS];
/* Interleaved resource/map halfwords; LookupStoryMap advances by two and
 * searches without a bound or sentinel. The count describes owned storage. */
enum {
    STORY_MAP_RESOURCE_FIELD = 0,
    STORY_MAP_ID_FIELD = 1,
    STORY_MAP_ENTRY_SHORTS = 2,
    STORY_MAP_ENTRY_COUNT = 142
};
extern short StoryMapTable[STORY_MAP_ENTRY_COUNT * STORY_MAP_ENTRY_SHORTS];
extern unsigned short StoryCaptionPalette[16];
extern XaTrack StoryAudioTracks[];
extern short StoryExitFrame, StoryNextSequenceKind, StoryPicture;
extern unsigned char *StoryCaptionCursor;
extern short *StoryPortraitList;
extern StoryScreenEffect StoryFade, StoryTint, StoryWarp;
extern unsigned char StoryPortraitStates[STORY_PORTRAIT_STATE_COUNT];
extern PointerBundle *StoryFaceArchives[STORY_FACE_ACTOR_COUNT];
extern short StoryFaceOwners[STORY_MODEL_COUNT];
extern void *StoryVisuals[STORY_MODEL_COUNT];
extern short StoryPortraitSlot, StoryCharacterTextureSlot, StorySpriteSlot;
extern short StoryTextureModels[STORY_CHARACTER_TEXTURE_SLOTS];
extern short StoryCostumeModels[STORY_COSTUME_MODEL_COUNT];
extern char *StoryCharacterNames[STORY_CHARACTER_MODEL_COUNT];
extern char *StoryObjectNames[STORY_OBJECT_MODEL_COUNT];
extern void *StoryPictures[STORY_PICTURE_COUNT];

void LoadStoryScript(int resource);
void InitStoryScene(void);
void FreeStoryScene(void);
int LookupStoryMap(short resource);
void LoadStoryTextureArchive(char *path);
int UploadStoryTextureArchive(void *data);
ModelHeader *LoadStoryCharacter(short texture_mode, char *name);
ModelHeader *LoadStoryObject(char *name, int load_texture);
GsSPRITE *LoadStorySprite(char *name, short scale);
ModelHeader *LoadStoryClothing(char *name);
ModelInstance *SetStoryClothingTexture(ModelInstance *model, int identity);
int LoadStoryPortrait(char *name);

#endif
