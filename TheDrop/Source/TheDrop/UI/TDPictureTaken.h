// THE DROP - the picture somebody has just taken, on the camera's own little screen for three seconds: a page with a lamp in the middle of it, an empty sheet, or writing that only the
// light from the side brings out. It is taken with one frame of a scene capture from where his eyes are, exposed for what is in the middle of it.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Styling/SlateBrush.h"
#include "TDPictureTaken.generated.h"

class SBox;
class STextBlock;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;

UCLASS(ClassGroup=(TheDrop))
class THEDROP_API UTDPictureTaken : public UActorComponent
{
	GENERATED_BODY()

public:
	UTDPictureTaken();

	// From: the lens. HalfCm: half of what has to be in it, across. Lux: reckoned on the thing, for the log and in case nothing can be read back. Shaken: he did not hold still. Line: what the camera says under it
	void Take(const FVector& From, const FVector& At, double HalfCm, double Lux, bool bShaken, const FText& Line, const TArray<AActor*>& NotInIt);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Show(bool bShow);

	UPROPERTY(Transient) TObjectPtr<USceneCaptureComponent2D> Lens;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> Sharp;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> Coarse;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> Meter;

	FSlateBrush Print;
	TSharedPtr<SBox> Card;
	TSharedPtr<STextBlock> Under;
	float Left = 0.f;
};
