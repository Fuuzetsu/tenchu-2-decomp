#include "movie_stream.h"
#include "audio.h"
#include "memory.h"
#include "pad.h"
#include "save_state.h"

void OpenGameMovie(char *path, int rgb24)
{
    RECT rectangle = {0, 0, 512, 512};

    GsInitGraph2(320, 240, 0x34, 1, rgb24);
    SsSetSerialAttr(0, 0, 1);
    ClearImage(&rectangle, BackgroundColor[0], BackgroundColor[1], BackgroundColor[2]);
    DrawSync(0);
    GameMovieSuppressUpload = 0;
    GameMovieRing = valloc(MOVIE_RING_SECTORS * MOVIE_SECTOR_BYTES);
    GameMovieVlc0 = valloc(MOVIE_VLC_BUFFER_BYTES);
    GameMovieVlc1 = valloc(MOVIE_VLC_BUFFER_BYTES);
    GameMovieImage0 = valloc(MOVIE_IMAGE_BUFFER_BYTES);
    GameMovieImage1 = valloc(MOVIE_IMAGE_BUFFER_BYTES);
    while (!CdSearchFile(&GameMovieFile, path))
        ;
    InitGameMovieDecoder(rgb24);
    InitGameMovieStream(&GameMovieFile.pos);
    DecDCTvlcBuild(GameMovieVlcTable);
    DecodeNextGameMovieVlc();
}

int DecodeGameMovieFrame(void)
{
    CdlLOC position;

    DecDCTin(GameMovieDecoder.vlc[GameMovieDecoder.vlc_index],
        GameMovieDecoder.rgb24 ? 3 : 2);
    DecDCTout((unsigned long *)GameMovieDecoder.image[GameMovieDecoder.image_index],
        GameMovieDecoder.slice.w * (((GameMovieDecoder.slice.h - 1) / MOVIE_MACROBLOCK_PIXELS + 1) * MOVIE_MACROBLOCK_PIXELS) / 2);
    if (DecodeNextGameMovieVlc() == -1) {
        if (StGetBackloc(&position) <= 0)
            position = GameMovieFile.pos;
        StartGameMovieRead(&position);
    }
    SyncGameMovieDecoder();
    return GameMovieFrame;
}

void CloseGameMovie(void)
{
    DecDCToutCallback(0);
    StUnSetRing();
    CdControlB(CdlPause, 0, 0);
    vfree(GameMovieRing);
    vfree(GameMovieVlc0);
    vfree(GameMovieVlc1);
    vfree(GameMovieImage0);
    vfree(GameMovieImage1);
}

void SetGameMovieVolume(short volume)
{
    if (volume < 0)
        volume = SaveState->music_volume;
    SsSetSerialVol(0, volume, volume);
}

void InitGameMovieDecoder(int rgb24)
{
    short width = MOVIE_MACROBLOCK_PIXELS;

    GameMovieDecoder.vlc_index = 0;
    GameMovieDecoder.image_index = 0;
    GameMovieDecoder.done = 0;
    GameMovieDecoder.rgb24 = rgb24;
    GameMovieDecoder.vlc[0] = GameMovieVlc0;
    GameMovieDecoder.vlc[1] = GameMovieVlc1;
    GameMovieDecoder.image[0] = GameMovieImage0;
    GameMovieDecoder.image[1] = GameMovieImage1;
    GameMovieDecoder.frame.x = GameMovieOriginX;
    GameMovieDecoder.frame.y = GameMovieOriginY;
    GameMovieDecoder.slice.x = GameMovieOriginX;
    GameMovieDecoder.slice.y = GameMovieOriginY;
    if (rgb24)
        width = MOVIE_MACROBLOCK_PIXELS * 3 / 2;
    GameMovieDecoder.slice.w = width;
}

void InitGameMovieStream(CdlLOC *position)
{
    DecDCTReset(0);
    DecDCToutCallback(GameMovieDecodeCallback);
    StSetRing(GameMovieRing, MOVIE_RING_SECTORS);
    StSetStream(GameMovieDecoder.rgb24, 0, -1, 0, 0);
    StartGameMovieRead(position);
}
