#include "executable.h"
#include "introduction.h"
#include "mission.h"
#include "mission_results.h"
#include "movie.h"

/* Campaign presentation, mission loading, module and save-executable paths. */
char SaveExecutablePath[] = "\\TENCHU2\\SAVE.EXE;1";
char MissionLoadingImagePath[] = "o:\\cdimage\\game\\image\\kuji.tim";
char IntroductionTitlePath[] = "o:\\cdimage\\game\\image\\intro\\introx.tim";
char IntroductionSubtitlePath[] = "o:\\cdimage\\game\\image\\intro\\introxx.tim";
char IntroductionBackgroundFormat[] = "%sintro\\nback%d.tim";
char GameImageDirectory[] = "o:\\cdimage\\game\\image\\";
char IntroductionTextFormat[] = "%sintro\\intro%d.tim";
char IntroductionAudioPath[] = "\\TENCHU2\\XA\\NARAT_J.XA;1";
char GameMovieModulePath[] = "o:\\cdimage\\game\\module\\movie.bin";
char GameMoviePathFormat[] = "\\TENCHU2\\MOVIE\\MOV%02dS.STR;1";
char EventModulePath[] = "o:\\cdimage\\game\\module\\event.bin";
char ResultsImagePath[] = "o:\\cdimage\\game\\image\\result.tim";
char ResultNumbersImagePath[] = "o:\\cdimage\\game\\image\\rsltnum.tim";
char ResultRanksImagePath[] = "o:\\cdimage\\game\\image\\rank.tim";
char MissionFailureImageFormat[] = "%sgover_%c.tim";
char MissionMusicPath[] = "\\TENCHU2\\XA\\MUSIC_J.XA;1";
char MissionTitleFormat[] = "%stitle\\%d.tim";
char MissionDataModulePath[] = "o:\\cdimage\\game\\module\\datamng.bin";
char MissionWeaponArchivePath[] = "o:\\cdimage\\game\\weapon\\weapon.arc";
char MissionPackFormat[] = "%sgame\\%c_%02d.cab";
char MissionPackDirectory[] = "o:\\cdimage\\game\\cab\\";
char PauseImagePath[] = "o:\\cdimage\\game\\image\\paused.tim";
