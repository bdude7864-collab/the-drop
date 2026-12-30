// THE DROP - the game's type. Open-licence faces (tools/fonts/FONTS.md), never the engine's default Roboto:
//   Title  Anton: tall and condensed, a documentary title card (place names)
//   Mono   Anonymous Pro: tracked caps like a survey tag or a stamped label (keys, depths, counters, hints)
//   Body   Crimson Text: anything a person wrote (tips, paper titles, transcripts)
// and two hands, for what somebody writes while one looks on:
//   Pencil Reenie Beanie, in block capitals: Eli's
//   Quill  Homemade Apple: Dr Shah's
// Loaded straight from Content/Slate/Fonts, so they also work on the loading screen's own thread. If a file is
// missing the engine font stands in, so nothing ever draws blank.
#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"

namespace TDFonts
{
	// Tracking is in thousandths of an em.
	THEDROP_API FSlateFontInfo Title(float Size, int32 Tracking = 40);
	THEDROP_API FSlateFontInfo Mono(float Size, bool bBold = true, int32 Tracking = 140);
	THEDROP_API FSlateFontInfo Body(float Size, bool bItalic = false, bool bSemiBold = false);
	THEDROP_API FSlateFontInfo Pencil(float Size);
	THEDROP_API FSlateFontInfo Quill(float Size);
}
