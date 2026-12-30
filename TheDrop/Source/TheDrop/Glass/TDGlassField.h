// THE DROP - draws the whole panes of a street together, and the painted rooms behind all of its windows.
// Every window of its own is a sheet of glass and a card with a room on it, two things that the renderer looks at in every frame and draws one after the other;
// Halloran Court has 288 of them. Here all that share a material, a direction and thirty metres of street become one thing each. The panes themselves keep their
// place, their collision and their fate: as soon as one is struck it leaves its place here empty and falls to pieces on its own.
// TD_GlassField 0 before a level is loaded leaves every pane to itself.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "UObject/ObjectKey.h"
#include "TDGlassField.generated.h"

class ATDBreakableGlass;
class UInstancedStaticMeshComponent;

UCLASS()
class THEDROP_API UTDGlassField : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	// A pane that has just begun to play. It is gathered in when its level has settled.
	void Add(ATDBreakableGlass* Glass);

	// It has been struck: from now on it draws itself.
	void Struck(const ATDBreakableGlass* Glass);

	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickable() const override { return Waiting.Num() > 0; }
	virtual TStatId GetStatId() const override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FPlace
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> In;
		int32 At = INDEX_NONE;
	};

	void Gather();

	TArray<TWeakObjectPtr<ATDBreakableGlass>> Waiting;
	TMap<TObjectKey<ATDBreakableGlass>, FPlace> Places;
	int32 Quiet = 0;        // frames since the last one came
};
