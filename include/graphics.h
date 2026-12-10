#ifndef TENCHU2_GRAPHICS_H
#define TENCHU2_GRAPHICS_H

enum {
    TIM_MODE_MASK = 3,
    TIM_HAS_CLUT = 8,
    TIM_DEPTH_8BIT = 1,
    TIM_CLUT_4BIT_COLORS = 16,
    TIM_CLUT_8BIT_COLORS = 256,
    TIM_PIXEL_RGB_MASK = 0x7fff,
    TIM_PIXEL_STP = 0x8000,
    SPRITE_UNIT_SCALE = 4096,
    TEXTURE_NEUTRAL_COLOR = 128,
    BACKGROUND_CELL_SIZE = 16
};

typedef struct RECT {
    short x, y, w, h;
} RECT;

typedef struct DR_ENV {
    unsigned long tag, code[15];
} DR_ENV;

typedef struct DRAWENV {
    RECT clip;
    short ofs[2];
    RECT tw;
    unsigned short tpage;
    unsigned char dtd, dfe, isbg, r0, g0, b0;
    DR_ENV dr_env;
} DRAWENV;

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

typedef struct GsCELL {
    unsigned char u, v;
    unsigned short cba, flag, tpage;
} GsCELL;

typedef struct GsMAP {
    unsigned char cellw, cellh;
    unsigned short ncellw, ncellh;
    GsCELL *base;
    unsigned short *index;
} GsMAP;

typedef struct GsBG {
    unsigned long attribute;
    short x, y, w, h;
    short scrollx, scrolly;
    unsigned char r, g, b;
    GsMAP *map;
    short mx, my, scalex, scaley;
    long rotate;
} GsBG;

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

enum {
    DRAW_BUFFER_COUNT = 2,
    DRAW_BUFFER_BYTES = 0x14000,
    ORDERING_TABLE_BITS = 11,
    ORDERING_ACTIVE_TAGS = 1 << ORDERING_TABLE_BITS,
    ORDERING_PREFIX_BYTES = 64
};

/* Both active lists have a preceding 64-byte interval. Its original type and
 * purpose are unknown; only tags are passed to the ordering-table routines. */
typedef struct OrderingPageStorage {
    unsigned char unidentified[ORDERING_PREFIX_BYTES];
    GsOT_TAG tags[ORDERING_ACTIVE_TAGS];
} OrderingPageStorage;

typedef struct GsRVIEW2 {
    long vpx, vpy, vpz;
    long vrx, vry, vrz;
    long rz;
    struct GsCOORDINATE2 *super;
} GsRVIEW2;

typedef struct TILE {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    short w, h;
} TILE;

typedef struct TILE_1 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
} TILE_1;

typedef struct SPRT {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
    short w, h;
} SPRT;

typedef struct SPRT_8 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
} SPRT_8;

typedef struct POLY_F3 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0, x1, y1, x2, y2;
} POLY_F3;

typedef struct POLY_F4 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0, x1, y1, x2, y2, x3, y3;
} POLY_F4;

typedef struct POLY_G4 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char r1, g1, b1, pad1;
    short x1, y1;
    unsigned char r2, g2, b2, pad2;
    short x2, y2;
    unsigned char r3, g3, b3, pad3;
    short x3, y3;
} POLY_G4;

typedef struct LINE_G2 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char r1, g1, b1, pad;
    short x1, y1;
} LINE_G2;

typedef struct LINE_F2 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0, x1, y1;
} LINE_F2;

typedef struct LINE_F3 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0, x1, y1, x2, y2;
    unsigned long pad;
} LINE_F3;

typedef struct POLY_FT4 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
    short x1, y1;
    unsigned char u1, v1;
    unsigned short tpage;
    short x2, y2;
    unsigned char u2, v2;
    unsigned short pad2;
    short x3, y3;
    unsigned char u3, v3;
    unsigned short pad3;
} POLY_FT4;

/* PsyQ textured Gouraud primitive layouts and color assignment macros. */
typedef struct POLY_GT3 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
    unsigned char r1, g1, b1, p1;
    short x1, y1;
    unsigned char u1, v1;
    unsigned short tpage;
    unsigned char r2, g2, b2, p2;
    short x2, y2;
    unsigned char u2, v2;
    unsigned short pad2;
} POLY_GT3;

typedef struct POLY_GT4 {
    unsigned long tag;
    unsigned char r0, g0, b0, code;
    short x0, y0;
    unsigned char u0, v0;
    unsigned short clut;
    unsigned char r1, g1, b1, p1;
    short x1, y1;
    unsigned char u1, v1;
    unsigned short tpage;
    unsigned char r2, g2, b2, p2;
    short x2, y2;
    unsigned char u2, v2;
    unsigned short pad2;
    unsigned char r3, g3, b3, p3;
    short x3, y3;
    unsigned char u3, v3;
    unsigned short pad3;
} POLY_GT4;

#define setRGB0(p, r, g, b) (p)->r0 = (r), (p)->g0 = (g), (p)->b0 = (b)
#define setRGB1(p, r, g, b) (p)->r1 = (r), (p)->g1 = (g), (p)->b1 = (b)
#define setRGB2(p, r, g, b) (p)->r2 = (r), (p)->g2 = (g), (p)->b2 = (b)
#define setRGB3(p, r, g, b) (p)->r3 = (r), (p)->g3 = (g), (p)->b3 = (b)
#define setXY4(p, x_0, y_0, x_1, y_1, x_2, y_2, x_3, y_3) \
    (p)->x0 = (x_0), (p)->y0 = (y_0), (p)->x1 = (x_1), (p)->y1 = (y_1), \
    (p)->x2 = (x_2), (p)->y2 = (y_2), (p)->x3 = (x_3), (p)->y3 = (y_3)

void SetDispMask(int mask);
long SetVideoMode(long mode);
void GsInitGraph(unsigned short width, unsigned short height,
                 unsigned short mode, unsigned short dither,
                 unsigned short vram_mode);
void GsInitGraph2(unsigned short width, unsigned short height,
                  unsigned short mode, unsigned short dither,
                  unsigned short vram_mode);
void GsDefDispBuff(unsigned short x0, unsigned short y0,
                   unsigned short x1, unsigned short y1);
void GsInit3D(void);
void GsSetProjection(long distance);
void FntLoad(int x, int y);
int FntOpen(int x, int y, int width, int height, int background, int count);
void SetSprt(SPRT *sprite);
int ClearImage(RECT *rect, unsigned char r, unsigned char g, unsigned char b);
int DrawSync(int mode);
int ResetGraph(int mode);
int LoadImage(RECT *rect, unsigned long *pixels);
DRAWENV *GetDrawEnv(DRAWENV *environment);
int LoadImage2(RECT *rect, unsigned long *pixels);
int StoreImage2(RECT *rect, unsigned long *pixels);
unsigned short GetTPage(int mode, int blend, int x, int y);
unsigned short GetClut(int x, int y);
void GsGetTimInfo(unsigned long *image, GsIMAGE *tim);
void GsSortSprite(GsSPRITE *sprite, GsOT *ot, unsigned short priority);
void GsSortBg(GsBG *background, GsOT *ot, unsigned short priority);
void SetPolyFT4(POLY_FT4 *quad);
void GsSortPoly(void *primitive, GsOT *ot, unsigned short priority);
void GsSwapDispBuff(void);
void GsSortClear(unsigned char r, unsigned char g, unsigned char b, GsOT *ot);
void GsDrawOt(GsOT *ot);
void GsClearOt(unsigned short offset, unsigned short point, GsOT *ot);
unsigned char *GsGetWorkBase(void);
void GsSetWorkBase(unsigned char *packet);
long GsSetRefView2(GsRVIEW2 *view);

extern unsigned char BackgroundRed;
extern unsigned char BackgroundGreen;
extern unsigned char BackgroundBlue;
extern unsigned char BackgroundColor[3];
extern short DeferImageSync;
extern GsIMAGE LoadedImage;
extern GsOT *CurrentOrderingTable;
extern GsOT OrderingTables[DRAW_BUFFER_COUNT];
extern OrderingPageStorage OrderingPages[DRAW_BUFFER_COUNT];
extern unsigned char *CurrentDrawPackets;
extern int DrawPacketBytes;
/* Font allocation cursor, reset by PresentFrame before changing drawing pages. */
extern short MenuGlyphCursor;
extern int FrameLateness, LateFramePhase;
extern char LoadingImagePath[];

GsIMAGE *LoadTimImage(unsigned long *data);
void InitGraphicsSystem(void);
void ClearGameVram(void);
short LoadTimBundle(void *data);
GsSPRITE *CreateSprite(GsIMAGE *image);
void DrawSprite(GsSPRITE *sprite, short priority);
void FreeSprite(GsSPRITE *sprite);
GsBG *CreateBackground(GsIMAGE *image);
void DrawBackground(GsBG *background, short priority);
void FreeBackground(GsBG *background);
void InitEffectSprite(GsSPRITE *sprite, GsIMAGE *image, int blend);
void InitEffectGouraudQuad(POLY_GT4 *quad, GsIMAGE *image, int blend);
void InitEffectFlatQuad(POLY_FT4 *quad, GsIMAGE *image, int blend);
short PresentFrame(short interval);
short SwitchDrawingBuffer(short interval);
void CompactOrderingTable(void);
/* Tile/line helpers pack the texture-page blend mode into bits 0..1 and use
 * bit 2 to enable semitransparency. Quad helpers take a separate boolean. */
enum { DRAW_BLEND_ENABLE = 4 };

void DrawTexturedQuad(POLY_GT4 *quad, int depth, short semi_transparent);
void DrawFlatTexturedQuad(POLY_FT4 *quad, int depth, short semi_transparent);
void DrawPointTile(TILE *tile, short blend, int depth);
void DrawRectangleTile(TILE *tile, short blend, int depth);
void DrawGouraudLine(LINE_G2 *line, short blend, int depth);
void DrawFlatQuad(POLY_F4 *quad, int depth, short semi_transparent);
void DrawTexturePage(short x, short y, int blend, int depth);

#endif
