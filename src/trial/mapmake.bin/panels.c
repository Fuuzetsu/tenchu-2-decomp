#include "trial_editor.h"
#include "gpu_packets.h"

void DrawTrialEditorPanels(void)
{
    /* The original copies these border parameters to the stack, but never
     * consumes them. Retain that initialization along with the panel draws. */
    RECT border = {-151, 49, 41, 71};
    CVECTOR border_color = {176, 32, 32, 0};
    POLY_G4 *quad;
    DR_TPAGE *page;

    quad = (POLY_G4 *)GsGetWorkBase();
    setPolyG4(quad);
    setRGB0(quad, 0, 0, 0);
    setRGB1(quad, 0, 0, 0);
    setRGB2(quad, 16, 16, 128);
    setRGB3(quad, 16, 16, 128);
    setXY4(quad, -152, 40, -112, 40, -152, 104, -112, 104);
    setSemiTrans(quad, 1);
    addPrim(CurrentOrderingTable->org + 80, quad);
    page = (DR_TPAGE *)(quad + 1);
    setDrawTPage(page, 0, 1, getTPage(0, 1, 640, 0));
    addPrim(CurrentOrderingTable->org + 80, page);
    quad = (POLY_G4 *)(page + 1);

    if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
        setPolyG4(quad);
        setRGB0(quad, 0, 0, 0);
        setRGB1(quad, 0, 0, 0);
        setRGB2(quad, 0, 0, 0);
        setRGB3(quad, 0, 0, 0);
        setXY4(quad, -85, 92, 120, 92, -85, 112, 120, 112);
        setSemiTrans(quad, 1);
        addPrim(CurrentOrderingTable->org + 80, quad);
        page = (DR_TPAGE *)(quad + 1);
        setDrawTPage(page, 0, 1, getTPage(0, 0, 640, 0));
        addPrim(CurrentOrderingTable->org + 80, page);
    }
    GsSetWorkBase((unsigned char *)(page + 1));
}
