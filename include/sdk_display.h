#ifndef TENCHU2_SDK_DISPLAY_H
#define TENCHU2_SDK_DISPLAY_H

#include "sdk_sprite.h"
#include "model.h"

typedef struct DISPENV {
    RECT disp, screen;
    unsigned char isinter, isrgb24, pad0, pad1;
} DISPENV;

extern DRAWENV GsDRAWENV;
extern DISPENV GsDISPENV;
extern RECT CLIP2;
extern short PSDIDX, PSDGPU;
/* Descriptive names for the SDK's paired display origins and clear packets. */
extern short SdkDisplayX[2], SdkDisplayY[2];
extern short SdkDisplayOffsetX[2], SdkDisplayOffsetY[2];
extern TILE SdkClearTiles[2];
extern MATRIX SdkInitialLightMatrix, SdkInitialColorMatrix;
extern MATRIX GsIDMATRIX2;

/* Descriptive names for the two complete internal GS initialization bodies. */
void GsConfigureDisplay(unsigned short width, unsigned short height,
                        unsigned short mode, unsigned short dither,
                        unsigned short vram_mode);
void GsResetGraphState(unsigned short width, unsigned short height);
void GsSetDrawBuffClip(void);
void gte_init(void);
void InitGeom(void);
void SetFarColor(long r, long g, long b);
void SetGeomOffset(long x, long y);
long GetVideoMode(void);
DRAWENV *PutDrawEnv(DRAWENV *environment);
DISPENV *PutDispEnv(DISPENV *environment);
void AddPrim(void *tag, void *primitive);

#endif
