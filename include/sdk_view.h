#ifndef TENCHU2_SDK_VIEW_H
#define TENCHU2_SDK_VIEW_H

#include "graphics.h"
#include "model.h"

extern MATRIX GsIDMATRIX2;
extern MATRIX GsWSMATRIX_ORG;

void gte_rotate_z_matrix(MATRIX *matrix, int angle);
void Gssub_make_matrix(MATRIX *matrix, short sine, short cosine, signed char axis);

/* Descriptive names for the three internal GS_131 helpers. */
void GsScaleReferenceView(GsRVIEW2 *view, GsRVIEW2 *scaled);
long GsMaxViewCoordinate(GsRVIEW2 *view);
int GsViewCoordinateBits(long value);

#endif
