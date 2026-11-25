#ifndef TENCHU2_SDK_SPRITE_H
#define TENCHU2_SDK_SPRITE_H

#include "sdk_graphics.h"
#include "geometry.h"

extern MATRIX GsIDMATRIX;
extern short GsORGOFSX, GsORGOFSY;
extern char SdkPacketPriorityError[];

/* Descriptive name for the SDK's internal ordering-table insertion helper. */
unsigned long *GsLinkPacket(unsigned long *packet, GsOT *ot,
                            unsigned short priority, unsigned char length);
MATRIX *RotMatrix(SVECTOR *rotation, MATRIX *matrix);
MATRIX *ScaleMatrix(MATRIX *matrix, VECTOR *scale);
MATRIX *TransMatrix(MATRIX *matrix, VECTOR *translation);
long GetGeomScreen(void);

#endif
