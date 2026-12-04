#include "story_resource.h"

/* Original development paths and disc XA filename; preserve spelling and case. */
char StoryMusicPath[] = "\\TENCHU2\\XA\\EVENT_J.XA;1";
char StoryHudPath[] = "o:\\cdimage\\game\\weapon\\weapon.arc";

/* Caption glyphs use transparent zero and fifteen identical white entries. */
unsigned short StoryCaptionPalette[16] = {
    0, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff,
    0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff
};

char StoryArchiveFormat[] = "%sEVENT\\E%d.ARC";
char StoryRootDirectory[] = "o:\\cdimage\\game\\cab\\";
char StoryPackFormat[] = "%sEVENT\\E%d.CAB";
char StoryScriptFormat[] = "%sE%d.EVT";
char StoryEventDirectory[] = "o:\\cdimage\\game\\event\\";
char StoryFaceArchiveFormat[] = "%s%s.arc";
char StoryModelFormat[] = "%s%s.mdl";
char StoryObjectDirectory[] = "o:\\cdimage\\game\\weapon\\";
char StoryPictureFormat[] = "%sP%d.tim";
