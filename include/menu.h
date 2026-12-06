#ifndef TENCHU2_MENU_H
#define TENCHU2_MENU_H

#include "graphics.h"

/* Standalone sprite teardown visits 48 slots; the trial menu visits 68. */
#ifndef MENU_IMAGE_COUNT
#define MENU_IMAGE_COUNT 48
#endif

/* MENU.EXE's ten-byte image records. The terminating flag can also hide the
 * remaining records while the title draws its selectable entries separately. */
typedef struct MenuImageLayout {
    /* Fixed masks use unsigned bits; scroll-arrow expressions narrow to a
     * signed byte. Both views occupy the same byte in the image record. */
    union {
        unsigned char bits;
        signed char signed_byte;
    } flags;
    unsigned char image;
    short x, y, priority;
    unsigned char divisions, frame;
} MenuImageLayout;

enum MenuImageFlags {
    MENU_IMAGE_SPRITE = 1,
    MENU_IMAGE_BACKGROUND = 2,
    MENU_IMAGE_FLIP_X = 0x10,
    MENU_IMAGE_FLIP_Y = 0x20,
    MENU_IMAGE_HORIZONTAL_STRIP = 0x40,
    MENU_IMAGE_VERTICAL_STRIP = 0x80,
    MENU_IMAGE_END = 255
};

enum TitleMovieOptions {
    TITLE_MOVIE_OPENING = 1,
    TITLE_MOVIE_INTRO = 2
};

enum MenuTitleChoice {
    MENU_TITLE_TIMEOUT = -1,
    MENU_TITLE_MISSIONS,
    MENU_TITLE_TRIAL,
    MENU_TITLE_OPTIONS,
    MENU_TITLE_CHOICE_COUNT
};

/* Save-record/menu indices, separate from actor IDs and trial's one-based
 * character options. Tatsumaru uses only seven of the eleven mission slots. */
enum MenuCharacter {
    MENU_CHARACTER_RIKIMARU,
    MENU_CHARACTER_AYAME,
    MENU_CHARACTER_TATSUMARU,
    MENU_CHARACTER_COUNT
};

enum MenuRecordLayout {
    MENU_RECORD_VISIBLE_ROWS = 4,
    MENU_RECORD_MISSION_SLOTS = 11,
    MENU_RECORD_STAGE_END = 255
};

enum MenuButtons {
    MENU_BUTTON_SELECT = 1,
    MENU_BUTTON_START = 8,
    MENU_BUTTON_L2 = 0x100,
    MENU_BUTTON_R2 = 0x200,
    MENU_BUTTON_L1 = 0x400,
    MENU_BUTTON_R1 = 0x800,
    MENU_BUTTON_TRIANGLE = 0x1000,
    MENU_BUTTON_CONFIRM = 0x2000,
    MENU_BUTTON_CANCEL = 0x4000,
    MENU_BUTTON_SQUARE = 0x8000
};

/* Atlas indices, distinct from the input masks above. Low nibble: Start,
 * circle, cross, square, triangle. The high nibble selects the printed label. */
enum MenuButtonPrompt {
    MENU_PROMPT_PRELOAD = -2,
    MENU_PROMPT_RELEASE = -1, /* First argument releases the cached atlases. */
    MENU_PROMPT_NONE = -1,    /* Later arguments omit a prompt. */
    MENU_PROMPT_CIRCLE_SELECT = 0x01,
    MENU_PROMPT_CROSS_CANCEL = 0x22,
    MENU_PROMPT_START_BEGIN = 0x50,
    MENU_PROMPT_CIRCLE_BEGIN = 0x51,
    MENU_PROMPT_START_RETRY = 0x70,
    MENU_PROMPT_START_FINISH = 0x80,
    MENU_PROMPT_CIRCLE_FINISH = 0x81,
    MENU_PROMPT_CROSS_FINISH = 0x82,
    MENU_PROMPT_CROSS_ERASE = 0x92,
    MENU_PROMPT_START_CONFIRM = 0xa0,
    MENU_PROMPT_CIRCLE_CONFIRM = 0xa1,
    MENU_PROMPT_CIRCLE_ACKNOWLEDGE = 0xb1
};

enum MenuPromptLayout {
    MENU_PROMPT_BUTTON_FRAMES = 5,
    MENU_PROMPT_LABEL_FRAMES = 12,
    MENU_PROMPT_FRAME_MASK = 15,
    MENU_PROMPT_LABEL_SHIFT = 4,
    MENU_PROMPT_GAP = 8
};

enum MenuTextMode {
    MENU_TEXT_MEASURE = -32768
};

enum MenuFadeMode {
    MENU_FADE_CLEAR_VRAM = -32768
};

enum MenuOption {
    MENU_OPTION_RECORDS,
    MENU_OPTION_DIFFICULTY,
    MENU_OPTION_SOUND_MODE,
    MENU_OPTION_VOLUME,
    MENU_OPTION_CONTROLS,
    MENU_OPTION_VIBRATION,
    MENU_OPTION_SAVE,
    MENU_OPTION_COUNT
};

enum MenuSaveOption {
    MENU_SAVE_LOAD,
    MENU_SAVE_WRITE,
    MENU_SAVE_ENABLE
};

/* Odd rows are live sliders; even rows select preview samples. */
enum MenuVolumeRow {
    MENU_VOLUME_MUSIC_SAMPLE,
    MENU_VOLUME_MUSIC_LEVEL,
    MENU_VOLUME_EFFECT_SAMPLE,
    MENU_VOLUME_EFFECT_LEVEL
};

enum MenuSaveOptionsMode {
    MENU_SAVE_CHOICES,
    MENU_SAVE_LOADING,
    MENU_SAVE_WRITING
};

enum MenuCardRequest {
    MENU_CARD_OP_NONE = 0,
    MENU_CARD_OP_EXIST = 1,
    MENU_CARD_OP_ACCEPT = 2,
    MENU_CARD_OP_READ = 3,
    MENU_CARD_OP_WRITE = 4,
    MENU_CARD_CHECK_PENDING = 1
};

extern char MenuMovieModulePath[], TrialExecutablePath[];
extern char TitleImageArchivePath[], OpeningMoviePath[], TitleMoviePath[];
extern short TitleMovieFlags;
extern MenuImageLayout TitleImageLayout[7];
/* Loading follows the archive count without a capacity check. */
/* Descriptor capacity follows the adjacent sprite table; loading is unchecked. */
extern GsIMAGE MenuImages[MENU_IMAGE_COUNT];
extern GsSPRITE *MenuSprites[MENU_IMAGE_COUNT];
extern GsBG *MenuBackground;
extern GsSPRITE MenuHorizontalSlice, MenuVerticalSlice;
extern RECT MenuFontRegions[2];
extern int MenuPreviousInput, MenuInput, MenuSelection, MenuFade;
extern char OptionsImageArchivePath[], OptionsFontPath[], OptionsLargeFontPath[];
extern char MenuMusicPath[], MenuButtonImagePath[], MenuButtonLabelImagePath[];
extern void *OptionsFontData, *OptionsLargeFontData;
extern MenuImageLayout OptionsImageLayout[24];
extern MenuImageLayout DifficultyImageLayout[8], SoundModeImageLayout[7];
extern MenuImageLayout VolumeImageLayout[15], ControlTypeImageLayout[15];
extern MenuImageLayout VibrationImageLayout[7];
extern short MenuControlButtonFrames[4][9];
extern short MenuVolumeSoundEffects[10], MenuVolumeMusicTracks[10];
extern GsSPRITE *MenuButtonSprite, *MenuButtonLabelSprite;
extern short MenuButtonPromptY;
extern GsSPRITE *MenuFontSprite;
extern GsSPRITE *RecordNumberSprite;
extern POLY_FT4 RecordNumberQuad;
extern unsigned char RecordStageOrder[3][12];
extern MenuImageLayout RecordImageLayout[19];
/* The complete parallel intervals hold 256 pointers and halfwords. This
 * inferred capacity does not bound the parser or its trailing ID sentinel. */
enum { MENU_STAGE_TEXT_CAPACITY = 256 };
extern short MenuStageCount;
extern char *MenuStageNames[MENU_STAGE_TEXT_CAPACITY];
extern short MenuStageIds[MENU_STAGE_TEXT_CAPACITY];
extern char *MenuStageText;
extern char MenuStageTextPath[], MenuStageLineDelimiter[];
extern char PrologueBackgroundPath[], PrologueTextFirstPath[], PrologueTextLastPath[];
extern char MenuNarrationPath[];
extern char RecordTimeFormat[];
extern MenuImageLayout SaveOptionsImageLayout[6], SaveOptionsBackdropLayout[3];
extern int MenuSaveOptionsMode;
extern unsigned int MenuCardFlags[];
extern int MenuCardPort, MenuCardOperation;

short SetMenuImageArchive(void *data);
void DrawMenuImageLayout(MenuImageLayout *layout);
GsSPRITE *GetMenuSprite(int index);
GsSPRITE *SliceMenuSpriteHorizontal(GsSPRITE *sprite, short divisions, short frame);
GsSPRITE *SliceMenuSpriteVertical(GsSPRITE *sprite, short divisions, short frame);
GsBG *GetMenuBackground(int index);
void ClearMenuScreen(int fade);
void SelectMenuFont(short font);
void SetMenuFontMode(short mode);
int DrawMenuText(char *text, short x, short y);
int DrawMenuGlyph(unsigned short code, short x, short y, int narrow);
int DrawCenteredMenuText(char *text, short x, short y, short limit);
int UpdateMenuCardLoad(void);
int UpdateMenuCardSave(void);
void SetMenuFontRegions(RECT *regions);
void InitMenuMemoryCard(void);
int PollStartupMemoryCard(void);
extern char MenuSoundBankPath[];
void LoadMenuSound(short mode, short unused);
extern char MenuMotionPath[];
void LoadMenuMotion(short mode, short unused);
short RunTitleMenu(void);
void RunMissionMenu(void);
void RunPrologueScreen(void);
void RunOptionsMenu(void);
void RunRecordsMenu(void);
void LoadMenuStageNames(void);
void DrawRecordNumbers(char *text, short x, short y);
void RunDifficultyMenu(void);
void RunSoundModeMenu(void);
void RunVolumeMenu(void);
void RunControlTypeMenu(void);
void RunVibrationMenu(void);
void RunSaveOptionsMenu(void);
void DrawMenuButtonPrompts(short first, short second, short third);
void DrawTitleFade(int fade);

void OpenMenuMovie(char *path, int rgb24);
int DecodeMenuMovieFrame(void);
void CloseMenuMovie(void);
void SetMenuMovieVolume(short volume);

#endif
