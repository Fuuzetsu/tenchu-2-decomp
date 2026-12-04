#include "graphics.h"

/* PresentFrame retains these across calls; boot uses a simpler presenter. */
int LateFramePhase = 0;
int FrameLateness = 0;
