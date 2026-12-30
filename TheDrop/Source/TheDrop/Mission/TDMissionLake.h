// THE DROP - mission 4.3 "DW-3" in its one level: a lake without walls, a roof full of small lights, and a steel pipe that comes down out of it. The rules are TDMission43, TDStars, TDRecord and
// TDPeephole; this actor lets him float and swim, puts the lights out where he shines, and draws what he reads, holds on to and is looked at by. Console: TD_M43.
#pragma once

#include "CoreMinimal.h"
#include "Mission/TDMission43.h"
#include "Mission/TDMissionStage.h"
#include "Mission/TDPeephole.h"
#include "Mission/TDRecord.h"
#include "Mission/TDStars.h"
#include "TDMissionLake.generated.h"

class ATDPerson;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class USpotLightComponent;
class UStaticMeshComponent;
class UTexture2D;

UCLASS()
class THEDROP_API ATDMissionLake : public ATDMissionStage
{
	GENERATED_BODY()

public:
	ATDMissionLake();

	virtual void Tick(float DeltaSeconds) override;

	// ---- Lena, with everything on; her loops have their origin in her chest
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<ATDPerson> Lena;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Floats;
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Backs;                  // on her back, with her fins
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Hugs;                   // both arms round the pipe
	UPROPERTY(EditAnywhere, Category="Lena") TObjectPtr<UAnimSequence> Holds;                  // the box

	// ---- the lake; the pipe stands at 0, 0, the water is at 0
	UPROPERTY(EditAnywhere, Category="Lake") FVector StartAt = FVector(-38.0, -20.0, 0.0);
	UPROPERTY(EditAnywhere, Category="Lake") TArray<TObjectPtr<AActor>> Lights;                // what shows the lights: the roof, and the water that mirrors them
	UPROPERTY(EditAnywhere, Category="Lake") TObjectPtr<AActor> Water;
	UPROPERTY(EditAnywhere, Category="Lake") TArray<TObjectPtr<AActor>> Collars;               // of lime on the pipe, the lowest first
	UPROPERTY(EditAnywhere, Category="Lake") FVector2D MapMiddle = FVector2D(-14.0, -2.0);     // of the map of the lights
	UPROPERTY(EditAnywhere, Category="Lake") FVector2D MapSize = FVector2D(140.0, 70.0);
	UPROPERTY(EditAnywhere, Category="Lake") float LampEV = 4.8f;                              // what his eyes are set to in the light of his lamp
	UPROPERTY(EditAnywhere, Category="Lake") float DarkEV = -3.0f;                             // and when they have got used to there being none

	// ---- what hangs on the pipe
	UPROPERTY(EditAnywhere, Category="Box") TObjectPtr<AActor> Box;                            // shut, on the water, in its loop of cord
	UPROPERTY(EditAnywhere, Category="Box") float BoxAt = 78.f;                                // degrees round the pipe; the thin one stands at 0
	UPROPERTY(EditAnywhere, Category="Box") TObjectPtr<UMaterialInterface> GlassLook;          // what 128 by 80 dots are drawn with

protected:
	virtual void BeginPlay() override;
	virtual void Bound(ATDCharacter* Who) override;
	virtual void TickStage(float DeltaSeconds, ATDCharacter* Who) override;
	virtual FString Tells() const override;
	virtual bool GoesTo(const FString& Step, ATDCharacter* Who) override;
	virtual int32 AutoFrom(const TArray<FString>& Words) override;
	virtual void TickAuto(float DeltaSeconds, ATDCharacter* Who) override;

private:
	using EStep = TD::Mission::Well43::Step;

	enum class EBody : uint8 { Swims, AtPipe };

	struct FKeys
	{
		float Ahead = 0.f, Aside = 0.f;
		bool bUse = false, bHeld = false;
	};
	struct FPlate
	{
		FVector From = FVector::ZeroVector, To = FVector::ZeroVector;      // m
		FRotator Spin = FRotator::ZeroRotator;
		float For = -1.f, Big = 0.2f;                                      // s that it has been falling
	};
	struct FDrop { FVector At, V; float Size = 0.f, Left = 0.f; };

	void Act(const TD::Mission::Well43::Cue& Cue, ATDCharacter* Who);
	void ReadKeys(ATDCharacter* Who);
	void TickBody(float DeltaSeconds, ATDCharacter* Who);
	void TickLights(float DeltaSeconds, const ATDCharacter* Who);
	void TickBox(float DeltaSeconds, const ATDCharacter* Who);
	void TickHands(const ATDCharacter* Who);
	void TickLena(float DeltaSeconds, const ATDCharacter* Who);
	void TickLime(float DeltaSeconds, const ATDCharacter* Who);
	void TickEye(float DeltaSeconds, const ATDCharacter* Who);
	void TickDrops(float DeltaSeconds);
	void TickSounds(float DeltaSeconds, const ATDCharacter* Who);
	void Dresses();
	void Splashes(const FVector2D& At, float Big);
	void Takes(ATDCharacter* Who, double Round);                       // hold of the pipe, at so many degrees
	void Poses(UAnimSequence* Loop, float Rate = 1.f);
	void Places(const FVector& Chest, double Yaw, float Speed);
	void Rumble(float Strength, float Seconds) const;
	bool LooksAt(const ATDCharacter* Who, const FVector& Metres, double Degrees) const;
	FVector Round(double Degrees, double Radius, double Z) const { return FVector(Radius * FMath::Cos(FMath::DegreesToRadians(Degrees)), Radius * FMath::Sin(FMath::DegreesToRadians(Degrees)), Z); }
	UStaticMeshComponent* Piece(const TCHAR* Name, const TCHAR* Folder = TEXT("Lake43"));

	TD::Mission::Well43::Mission Logic;
	TD::Mission::Well43::Input In;
	EStep LastStep = EStep::Float;
	TUniquePtr<TD::Stars::Sky> Sky;
	TD::Stars::Eyes His;
	TD::Record::Story Story;
	TUniquePtr<TD::Record::Reader> Reader;
	TD::Record::Glass Dots;
	TD::Peephole::Camera Eye;
	TD::Peephole::Rims Lime;

	EBody Body = EBody::Swims;
	FKeys Keys, Script;
	bool bPressed = false, bDown = false, bZoomed = false;
	FVector At = FVector::ZeroVector, Flow = FVector::ZeroVector;      // his eyes, m; how he moves
	double Angle = 0.0, Off = 0.56;                                    // round the pipe, and how far from its middle
	float Bob = 0.f, HeldFor = 0.f, AwayFor = 0.f, SinkFor = -1.f, Shook = 0.f, StrokeIn = 0.f, LapIn = 2.f, GlassIn = 0.f, DripIn = 3.f, CreakIn = 0.f, KickFor = -1.f, ServoFor = 0.f, WheelAt = 0.f;
	float EyesEV = 4.8f, Lifts = 0.f, Tilts = 0.f, LastTurn = 0.f;
	bool bBoxFree = false, bReads = false, bMayShow = false, bHerBox = false, bEye = false, bDressed = false, bPumps = false, bLastLamp = true;
	double LastShare = -1.0;
	int32 CollarsLeft = 0, RingNext = 0;

	FVector LenaAt = FVector::ZeroVector;
	double LenaYaw = 0.0;
	TWeakObjectPtr<UAnimSequence> Posed;

	TArray<FPlate> Plates;
	TArray<FDrop> Drops;

	UPROPERTY(Transient) TObjectPtr<UPostProcessComponent> Pupils;
	UPROPERTY(Transient) TObjectPtr<USpotLightComponent> EyeLight;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> LitMap;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> GlassMap;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> LightLooks;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> WaterLook;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Glass;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> EyeGlow;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Open;                     // the box in somebody's hands
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Wheel;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Memory;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Push;
	float PushedFor = 0.f;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> EyeMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> EyeCable;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PlateMeshes;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> DropMeshes;

	bool bShowsBox = false;
	float ShowsFor = 0.f;
};
