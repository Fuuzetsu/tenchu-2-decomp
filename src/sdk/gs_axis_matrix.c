#include "sdk_view.h"

void Gssub_make_matrix(MATRIX *matrix, short sine, short cosine, signed char axis)
{
    *matrix = GsIDMATRIX;

    switch (axis) {
    case 'X':
    case 'x':
        matrix->m[1][1] = cosine;
        matrix->m[2][2] = cosine;
        matrix->m[1][2] = -sine;
        matrix->m[2][1] = sine;
        break;
    case 'Y':
    case 'y':
        matrix->m[0][0] = cosine;
        matrix->m[2][2] = cosine;
        matrix->m[0][2] = sine;
        matrix->m[2][0] = -sine;
        break;
    case 'Z':
    case 'z':
        matrix->m[0][0] = cosine;
        matrix->m[1][1] = cosine;
        matrix->m[0][1] = -sine;
        matrix->m[1][0] = sine;
        break;
    }
}
