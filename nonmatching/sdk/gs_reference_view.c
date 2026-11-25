#include "sdk_view.h"

long GsSetRefView2(GsRVIEW2 *view)
{
    GsRVIEW2 scaled;
    MATRIX temporary;
    MATRIX inverse;
    VECTOR translation;
    MATRIX *matrix = &GsWSMATRIX;
    long dx, dy, dz, distance, horizontal, sine, cosine;

    *matrix = GsIDMATRIX2;
    gte_rotate_z_matrix(matrix, 0ul - view->rz);
    GsScaleReferenceView(view, &scaled);
    dx = (unsigned long)scaled.vrx - scaled.vpx;
    dy = (unsigned long)scaled.vry - scaled.vpy;
    dz = (unsigned long)scaled.vrz - scaled.vpz;
    distance = SquareRoot0((unsigned long)dx * dx +
                          (unsigned long)dy * dy + (unsigned long)dz * dz);
    if (distance == 0)
        return 1;

    dy = (unsigned long)scaled.vpy - scaled.vry;
    sine = 0ul - ((long)((unsigned long)dy << 12) / distance);
    dx = (unsigned long)scaled.vrx - scaled.vpx;
    dz = (unsigned long)scaled.vrz - scaled.vpz;
    horizontal = SquareRoot0((unsigned long)dx * dx + (unsigned long)dz * dz);
    cosine = (long)((unsigned long)horizontal << 12) / distance;
    Gssub_make_matrix(&temporary, sine, cosine, 'x');
    MulMatrix(matrix, &temporary);

    if (horizontal != 0) {
        dx = (unsigned long)scaled.vrx - scaled.vpx;
        dz = (unsigned long)scaled.vrz - scaled.vpz;
        sine = 0ul - ((long)((unsigned long)dx << 12) / horizontal);
        cosine = (long)((unsigned long)dz << 12) / horizontal;
        Gssub_make_matrix(&temporary, sine, cosine, 'y');
        MulMatrix(matrix, &temporary);
    }

    /* Reload the original view after orientation; it can alias SDK matrices. */
    translation.vx = 0ul - view->vpx;
    translation.vy = 0ul - view->vpy;
    translation.vz = 0ul - view->vpz;
    ApplyMatrixLV(matrix, &translation, (VECTOR *)matrix->t);
    if (view->super) {
        GsGetLw(view->super, &temporary);
        TransposeMatrix(&temporary, &inverse);
        ApplyMatrixLV(&inverse, (VECTOR *)temporary.t, &translation);
        inverse.t[0] = 0ul - translation.vx;
        inverse.t[1] = 0ul - translation.vy;
        inverse.t[2] = 0ul - translation.vz;
        GsMulCoord2(matrix, &inverse);
        *matrix = inverse;
    }
    GsWSMATRIX_ORG = *matrix;
    return 0;
}
