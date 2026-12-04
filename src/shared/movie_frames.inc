#include "movie_stream.h"
#include "pad.h"

int DecodeNextGameMovieVlc(void)
{
    int count = MOVIE_POLL_LIMIT;
    unsigned long *frame;

    while (!(frame = GetNextGameMovieFrame())) {
        if (--count == 0)
            return -1;
    }
    GameMovieDecoder.vlc_index ^= 1;
    DecDCTvlc2(frame, GameMovieDecoder.vlc[GameMovieDecoder.vlc_index], GameMovieVlcTable);
    StFreeRing(frame);
    return 0;
}

unsigned long *GetNextGameMovieFrame(void)
{
    unsigned long *frame;
    StHEADER *header;
    int count = MOVIE_POLL_LIMIT;

    while (StGetNext(&frame, (unsigned long **)&header)) {
        if (--count == 0)
            return 0;
    }
    GameMovieFrame = header->frameCount;
    GameMovieWidth = header->width;
    GameMovieHeight = header->height;
    GameMovieDecoder.frame.w = GameMovieDecoder.rgb24 ? GameMovieWidth * 3 / 2 : GameMovieWidth;
    GameMovieDecoder.frame.h = GameMovieHeight;
    GameMovieDecoder.slice.h = GameMovieHeight;
    return frame;
}

void SyncGameMovieDecoder(void)
{
    /* The callback completes slices asynchronously; retain the retail poll count. */
    volatile unsigned long count = MOVIE_POLL_LIMIT;

    while (!GameMovieDecoder.done) {
        if (--count == 0) {
            GameMovieDecoder.done = 1;
            GameMovieDecoder.slice.x = GameMovieDecoder.frame.x;
            GameMovieDecoder.slice.y = GameMovieDecoder.frame.y;
        }
    }
    GameMovieDecoder.done = 0;
}

void StartGameMovieRead(CdlLOC *position)
{
    unsigned char mode = CdlModeSpeed;

    do {
        while (!CdControl(CdlSetloc, (unsigned char *)position, 0))
            ;
        while (!CdControl(CdlSetmode, &mode, 0))
            ;
        VSync(3);
    } while (!CdRead2(GameMovieReadMode));
}
