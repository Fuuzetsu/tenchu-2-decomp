#include "movie_stream.h"

/* Workspace passed to the preserved Sony VLC routines, not a recovered decoder.
 * DecDCTvlcBuild processes halfwords 4 through 0x87ff after expansion. */
unsigned short GameMovieVlcTable[MOVIE_VLC_TABLE_HALFWORDS] = {0};
