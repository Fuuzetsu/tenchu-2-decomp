#ifndef TENCHU2_GRAPHICS_H
#define TENCHU2_GRAPHICS_H

typedef struct RECT {
    short x, y, w, h;
} RECT;

typedef struct GsIMAGE {
    unsigned long pmode;
    short px, py;
    unsigned short pw, ph;
    unsigned long *pixel;
    short cx, cy;
    unsigned short cw, ch;
    unsigned long *clut;
} GsIMAGE;

typedef struct GsSPRITE {
    unsigned long attribute;
    short x, y;
    unsigned short w, h;
    unsigned short tpage;
    unsigned char u, v;
    short cx, cy;
    unsigned char r, g, b;
    short mx, my;
    short scalex, scaley;
    long rotate;
} GsSPRITE;

typedef struct GsOT_TAG {
    unsigned int p : 24;
    unsigned char num : 8;
} GsOT_TAG;

typedef struct GsOT {
    unsigned long length;
    GsOT_TAG *org;
    unsigned long offset;
    unsigned long point;
    GsOT_TAG *tag;
} GsOT;

void SetDispMask(int mask);
int ClearImage(RECT *rect, unsigned char r, unsigned char g, unsigned char b);
int DrawSync(int mode);
int LoadImage(RECT *rect, unsigned long *pixels);
unsigned short GetTPage(int mode, int blend, int x, int y);
void GsGetTimInfo(unsigned long *image, GsIMAGE *tim);
void GsSortSprite(GsSPRITE *sprite, GsOT *ot, unsigned short priority);
void GsSwapDispBuff(void);

extern unsigned char BackgroundRed;
extern unsigned char BackgroundGreen;
extern unsigned char BackgroundBlue;
extern short DeferImageSync;
extern GsIMAGE LoadedImage;
extern GsOT *CurrentOrderingTable;
extern char LoadingImagePath[];

GsIMAGE *LoadTimImage(unsigned long *data);
short LoadTimBundle(void *data);
GsSPRITE *CreateSprite(GsIMAGE *image);
void DrawSprite(GsSPRITE *sprite, short priority);
void FreeSprite(GsSPRITE *sprite);
short PresentFrame(short interval);
void CompactOrderingTable(void);

#endif
