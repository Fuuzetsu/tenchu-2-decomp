#ifndef TENCHU2_STORY_PLAYBACK_H
#define TENCHU2_STORY_PLAYBACK_H

#include "story_resource.h"

typedef struct StoryEffectCommand {
    short frame, kind;
    VECTOR position; /* pad is the command's identity, variant or warp phase. */
    short parameter0, heading, parameter2, duration;
} StoryEffectCommand;

typedef struct StoryExpression {
    short frame, model;
    unsigned int channels;
} StoryExpression;

/* Each of the two low channel bytes selects a texture or one of these commands. */
enum StoryExpressionKind {
    STORY_EXPRESSION_FLAMES = 12,
    STORY_EXPRESSION_START_ANIMATION = 13,
    STORY_EXPRESSION_STOP_ANIMATION = 14,
    STORY_EXPRESSION_UNCHANGED = 255
};

enum StoryCommandKind {
    STORY_SPARKS = 1, STORY_BLOOD, STORY_BLOOD_POOL, STORY_BLOOD_BURST,
    STORY_FADE_IN, STORY_FADE_OUT, STORY_WHITE_IN, STORY_WHITE_OUT,
    STORY_WARP, STORY_CLEAR_FADE_WARP, STORY_WATER_SPRAY, STORY_DUST,
    STORY_WATER_SPRAY_ALT,
    STORY_SHOW_PORTRAIT = 15, STORY_HIDE_PORTRAIT, STORY_LEAVES,
    STORY_DISPERSING_SMOKE, STORY_EXPLOSION, STORY_SMOKE, STORY_PICTURE,
    STORY_FLASH, STORY_CAMERA_ROLL, STORY_SPLASH, STORY_RADIAL_BLOOD,
    STORY_GREEN_BLOOD, STORY_FIXED_TINT, STORY_CLEAR_TINT, STORY_SLOW_BLOOD,
    STORY_TINT, STORY_SUBTRACT_TINT, STORY_WARP_ALT,
    STORY_PALE_BLOOD = 34, STORY_HIDE_MAP, STORY_SHOW_MAP,
    STORY_CAPTION, STORY_HIDE_CAPTION
};

enum StoryPortraitAge {
    STORY_PORTRAIT_FADE_IN = 1,
    STORY_PORTRAIT_OPAQUE = 9,
    STORY_PORTRAIT_FADE_OUT = 82,
    STORY_PORTRAIT_LAST_FRAME = 90
};

extern int StoryFaceUploadCount;
extern unsigned int StoryTintColor;
extern short StoryMapVisible, StoryResetHold;
extern unsigned short StoryPictureDuration, StoryPictureRemaining;
extern short StoryCaptionRemaining;
extern short StoryCaptionGlyphCounts[2], StoryCaptionPage;
extern short StoryResultsFadeDurations[];
extern GsSPRITE StoryPictureSprite;
extern GsSPRITE StoryPortraitSprites[STORY_PORTRAIT_CAPACITY];
extern GsIMAGE StoryFaceImage;
extern GsIMAGE StoryPaletteImage;

typedef struct StoryGlyph {
    unsigned short code;
    unsigned char bits[30];
} StoryGlyph;

extern RECT StoryCaptionRegions[2];
extern StoryGlyph StoryCustomGlyphs[];
extern unsigned long StoryGlyphPixels[32];

void UpdateStoryCommands(int frame);
void DrawStoryPresentation(int frame);
void StepStoryPresentation(int frame);
void UpdateStoryFaces(int frame);
GsIMAGE *ApplyStoryFaceTexture(void *image, int model);
void DecodeStoryFaceImage(unsigned long *data, GsIMAGE *image, int texture_slot);
GsIMAGE *PrepareStoryPaletteImage(unsigned long *data);
void SpawnStoryActorFlames(StoryMotion *motion, int option);
void PrepareStoryCaption(void);
int PackStoryCaption(unsigned char *text);
int DrawStoryCaption(short x, short y, unsigned long color);
unsigned char *FindStoryGlyph(unsigned short code);
int UploadStoryGlyph(unsigned short code);
unsigned long *ExpandStoryGlyph(unsigned char *glyph);
int GetStoryGlyphPosition(short *x, short *y);
long Krom2RawAdd2(unsigned short code);

#endif
