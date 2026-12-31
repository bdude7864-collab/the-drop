// THE DROP - loading screen widget (Slate). Shown by the movie player on its own thread while a map loads, so it keeps
// animating while the game thread is busy. It only draws what it was given: no UObject access after construction.
//
// Everything runs on its own clock, from the moment the screen goes up:
//  - the key art pushes in slowly and drifts, like a camera held on a tripod that is settling
//  - the frame is lit like a headlamp's throw: dark edges that breathe, and now and then a brown-out when the lamp's
//    connection jiggles
//  - film grain crawls over everything at 24 frames a second
//  - on the right a rope runs up past you with a mark every metre and the length paid out ticking up, as if you were
//    abseiling while the map loads
//  - the place name types itself out, then the depth, the card's kicker and the tip fade in
//  - a glimpse card ("DOUSE YOUR GLIM") sometimes shows two points of eyeshine at the edge of the light, for about a
//    second, and blinks. Never a jump scare: the loading screen is where you breathe.
//
// It changes as the player gets on (Progress, 0..1, from the story and the destination's depth): the light goes from
// warm daylight to cold and close, the lamp browns out more often, the grain gets heavier, the rope counter starts at
// the destination's depth, and once a Glim has been met its eyes can turn up on any screen, more often deeper down.
// A tip screen pins the last paper the player read in the corner, with how many of the sixteen they have.
#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

struct FSlateBrush;

class THEDROP_API STDLoadingScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(STDLoadingScreen)
		: _Image(nullptr)
		, _Progress(0.f)
		, _DepthMetres(0.f)
		, _GlimMet(false)
		, _Paper(nullptr)
		, _PapersFound(0)
		, _PapersTotal(16)
	{}
		// Full-bleed key art (16:9, title baked in). Owned by the caller and kept alive until the screen is gone.
		SLATE_ARGUMENT(const FSlateBrush*, Image)
		// Where you are going ("HALLORAN COURT") and how deep ("SURFACE", "-350 M").
		SLATE_ARGUMENT(FText, Place)
		SLATE_ARGUMENT(FText, Depth)
		// Small orange line above the tip, for evidence and glimpse cards ("EVIDENCE  ·  ...", "DOUSE YOUR GLIM").
		SLATE_ARGUMENT(FText, Kicker)
		// One rope-craft or safety tip, or the card's caption.
		SLATE_ARGUMENT(FText, Tip)
		// How far into the story, 0..1 (UTDGameInstance::GetStoryProgress, or the destination's depth if that is further).
		SLATE_ARGUMENT(float, Progress)
		SLATE_ARGUMENT(float, DepthMetres)
		SLATE_ARGUMENT(bool, GlimMet)
		// The last paper read (owned by the caller like Image), its title, and the count.
		SLATE_ARGUMENT(const FSlateBrush*, Paper)
		SLATE_ARGUMENT(FText, PaperTitle)
		SLATE_ARGUMENT(int32, PapersFound)
		SLATE_ARGUMENT(int32, PapersTotal)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

protected:
	// Repainted every frame: it is all animation.
	virtual bool ComputeVolatility() const override { return true; }

private:
	float Elapsed() const;
	TOptional<FSlateRenderTransform> ArtTransform() const;
	FText PlaceSoFar() const;
	FSlateColor Fade(FLinearColor Color, float From, float Over) const;
	float FitScale() const;

	mutable FVector2f Room = FVector2f(1920.f, 1080.f);      // the window's size in Slate's units, as of the last frame drawn

	double StartSeconds = 0.0;
	FText Place;
	uint32 Seed = 0;
	bool bEyes = false;
	float Progress = 0.f;
	FVector2f Drift = FVector2f(1.f, 0.f);
};
