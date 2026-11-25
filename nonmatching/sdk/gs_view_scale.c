#include "sdk_view.h"

void GsScaleReferenceView(GsRVIEW2 *view, GsRVIEW2 *scaled)
{
    int bits = GsViewCoordinateBits(GsMaxViewCoordinate(view));

    /* Copy XYZ only, in field order: shifted records may overlap. */
    if (bits > 15) {
        bits -= 15;
        scaled->vpx = view->vpx >> bits;
        scaled->vpy = view->vpy >> bits;
        scaled->vpz = view->vpz >> bits;
        scaled->vrx = view->vrx >> bits;
        scaled->vry = view->vry >> bits;
        scaled->vrz = view->vrz >> bits;
    } else {
        scaled->vpx = view->vpx;
        scaled->vpy = view->vpy;
        scaled->vpz = view->vpz;
        scaled->vrx = view->vrx;
        scaled->vry = view->vry;
        scaled->vrz = view->vrz;
    }
}
