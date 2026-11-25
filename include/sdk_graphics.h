#ifndef TENCHU2_SDK_GRAPHICS_H
#define TENCHU2_SDK_GRAPHICS_H

#include "graphics.h"

extern unsigned char *SdkWorkBase;
extern long HWD0, VWD0;
extern short SdkScreenPosition[2];
extern long GsLIGHT_MODE, GsCLIP3near;
/* Descriptive name for the otherwise unnamed 0x3fff initialization word. */
extern long SdkDepthLimit;

void GsSetDrawBuffOffset(void);
void SetGeomScreen(long distance);
void DrawOTag(unsigned long *tag);
void ClearOTagR(unsigned long *tags, int count);

#endif
