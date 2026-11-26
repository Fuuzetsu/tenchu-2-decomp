#ifndef TENCHU2_MENU_H
#define TENCHU2_MENU_H

#include "graphics.h"

/* MENU.EXE's ten-byte image records. The terminating flag can also hide the
 * remaining records while the title draws its selectable entries separately. */
typedef struct MenuImageLayout {
    unsigned char flags, image;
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

enum MenuButtons {
    MENU_BUTTON_START = 8,
    MENU_BUTTON_CONFIRM = 0x2000
};

extern char MenuMovieModulePath[], TrialExecutablePath[];
extern char TitleImageArchivePath[], OpeningMoviePath[], TitleMoviePath[];
extern short TitleMovieFlags;
extern MenuImageLayout TitleImageLayout[7];
extern GsIMAGE MenuImages[48];
extern GsSPRITE *MenuSprites[48];
extern GsBG *MenuBackground;
extern GsSPRITE MenuHorizontalSlice, MenuVerticalSlice;
extern RECT MenuFontRegions[2];

short SetMenuImageArchive(void *data);
void DrawMenuImageLayout(MenuImageLayout *layout);
GsSPRITE *GetMenuSprite(int index);
GsSPRITE *SliceMenuSpriteHorizontal(GsSPRITE *sprite, short divisions, short frame);
GsSPRITE *SliceMenuSpriteVertical(GsSPRITE *sprite, short divisions, short frame);
GsBG *GetMenuBackground(int index);
void ClearMenuScreen(int fade);
void SelectMenuFont(short font);
void SetMenuFontRegions(RECT *regions);
void InitMenuMemoryCard(void);
int PollStartupMemoryCard(void);
void LoadMenuSound(short mode, short unused);
short RunTitleMenu(void);
void RunMissionMenu(void);
void RunOptionsMenu(void);
void DrawTitleFade(int fade);

void OpenMenuMovie(char *path, int rgb24);
int DecodeMenuMovieFrame(void);
void CloseMenuMovie(void);
void SetMenuMovieVolume(short volume);

#endif
