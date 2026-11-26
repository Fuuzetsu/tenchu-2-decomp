#ifndef TENCHU2_MOVIE_STREAM_H
#define TENCHU2_MOVIE_STREAM_H

#include "cd.h"
#include "graphics.h"
#include "movie.h"

/* Shared game-side engine in game, menu and opening movie modules.
 * The GameMovie prefix identifies their common source and module-local state. */
typedef struct MovieDecoder {
    unsigned long *vlc[2];
    int vlc_index;
    unsigned short *image[2];
    int image_index;
    RECT frame, slice;
    int done, rgb24;
} MovieDecoder;

extern MovieDecoder GameMovieDecoder;
extern int GameMovieFrame, GameMovieWidth, GameMovieHeight, GameMovieReadMode;
extern int GameMovieOriginX, GameMovieOriginY;
extern short GameMovieSuppressUpload;
extern CdlFILE GameMovieFile;
extern unsigned long *GameMovieRing, *GameMovieVlc0, *GameMovieVlc1;
extern unsigned short *GameMovieImage0, *GameMovieImage1;
extern unsigned short GameMovieVlcTable[34816];

void InitGameMovieDecoder(int rgb24);
void InitGameMovieStream(CdlLOC *position);
void GameMovieDecodeCallback(void);
int DecodeNextGameMovieVlc(void);
unsigned long *GetNextGameMovieFrame(void);
void SyncGameMovieDecoder(void);
void StartGameMovieRead(CdlLOC *position);

void DecDCTReset(int mode);
void DecDCTin(unsigned long *buffer, int mode);
void DecDCTout(unsigned long *buffer, int words);
int DecDCToutCallback(void (*callback)(void));
int DecDCTvlc2(unsigned long *input, unsigned long *output, unsigned short *table);
void DecDCTvlcBuild(unsigned short *table);

#endif
