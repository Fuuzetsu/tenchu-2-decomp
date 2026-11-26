#ifndef TENCHU2_SAVE_MENU_H
#define TENCHU2_SAVE_MENU_H

/* The standalone controller shares phases 0..23 with MenuCardSavePhase. */
enum SaveScreenPhase {
    SAVE_SCREEN_CONFIRM_SKIP = 24,
    SAVE_SCREEN_INSERT_CARD = 25
};

extern int SaveScreenState, SaveScreenTicks, SaveScreenChoice;
extern char *SaveScreenBuffer;

void ClearSaveScreen(void);
int UpdateSaveScreen(void);

#endif
