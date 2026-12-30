#include "Body/TDPistolGrips.h"

namespace TDPistolGrips
{
namespace
{
struct FGrip
{
	FVector Wrist, Finger, Thumb;    // from the wrist to the knuckles; to the thumb's side
	float Angles[5][3][3];
};

// In the gun's own space (cm: +X along the barrel, +Y right, +Z up), written by blender/eli_arms/pistol_grips.py.
// The right hand high on the grip, its index finger along the frame, off the trigger.
const FGrip Right =
	{FVector(-10.3831f, 3.1952f, -0.0188f), FVector(0.9907f, 0.0886f, -0.1033f), FVector(0.1116f, -0.0936f, 0.9893f),
		{{{-4.5f, 14.0f, -1.1f}, {0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f}},
			{{23.1f, 1.6f, 0.6f}, {52.6f, 0.0f, 0.0f}, {66.0f, 0.0f, 0.0f}},
			{{14.8f, -6.1f, -1.6f}, {33.8f, 0.0f, 0.0f}, {66.0f, 0.0f, 0.0f}},
			{{4.0f, 0.5f, 0.0f}, {42.6f, 0.0f, 0.0f}, {31.9f, 0.0f, 0.0f}},
			{{0.1f, 35.0f, -54.9f}, {0.2f, 0.0f, 0.0f}, {15.3f, 0.0f, 0.0f}}}};
// The left hand's, in the order of TD::Gear::LeftHand.
const FGrip Left[5] = {
	// round the right hand, the thumb forward along the frame
	{FVector(-5.9937f, -5.2278f, -1.7925f), FVector(0.8629f, 0.0928f, -0.4967f), FVector(0.4987f, -0.3146f, 0.8076f),
		{{{55.5f, 25.3f, 21.3f}, {7.6f, 0.0f, 0.0f}, {19.1f, 0.0f, 0.0f}},
			{{56.7f, 16.1f, 13.6f}, {9.7f, 0.0f, 0.0f}, {16.3f, 0.0f, 0.0f}},
			{{44.7f, 5.8f, 4.1f}, {19.7f, 0.0f, 0.0f}, {21.5f, 0.0f, 0.0f}},
			{{57.9f, 19.4f, 16.7f}, {39.1f, 0.0f, 0.0f}, {31.6f, 0.0f, 0.0f}},
			{{-1.8f, 21.1f, 2.5f}, {2.7f, 0.0f, 0.0f}, {-4.6f, 0.0f, 0.0f}}}},
	// at the magazine pouch on the belt, out of sight: this one in camera space
	{FVector(16.0000f, -17.0000f, -50.0000f), FVector(0.3518f, 0.0503f, -0.9347f), FVector(0.7679f, 0.5556f, 0.3189f),
		{{{36.5f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f}, {6.6f, 0.0f, 0.0f}},
			{{23.4f, 5.8f, 2.3f}, {4.3f, 0.0f, 0.0f}, {23.6f, 0.0f, 0.0f}},
			{{28.5f, 26.4f, 13.3f}, {5.6f, 0.0f, 0.0f}, {9.1f, 0.0f, 0.0f}},
			{{34.2f, 9.7f, 5.5f}, {21.4f, 0.0f, 0.0f}, {24.2f, 0.0f, 0.0f}},
			{{12.4f, 2.2f, -33.6f}, {10.1f, 0.0f, 0.0f}, {9.1f, 0.0f, 0.0f}}}},
	// a magazine in the hand: the foot in the palm, the index finger along its front
	{FVector(-4.2998f, -0.9389f, -11.3967f), FVector(0.7003f, 0.1013f, 0.7067f), FVector(0.0739f, -0.9949f, 0.0693f),
		{{{36.5f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f}, {6.6f, 0.0f, 0.0f}},
			{{23.4f, 5.8f, 2.3f}, {4.3f, 0.0f, 0.0f}, {23.6f, 0.0f, 0.0f}},
			{{28.5f, 26.4f, 13.3f}, {5.6f, 0.0f, 0.0f}, {9.1f, 0.0f, 0.0f}},
			{{34.2f, 9.7f, 5.5f}, {21.4f, 0.0f, 0.0f}, {24.2f, 0.0f, 0.0f}},
			{{12.4f, 2.2f, -33.6f}, {10.1f, 0.0f, 0.0f}, {9.1f, 0.0f, 0.0f}}}},
	// open, the heel under the magazine's foot
	{FVector(-7.5061f, -1.9299f, -9.0510f), FVector(0.9314f, 0.3410f, -0.1276f), FVector(0.3311f, -0.9390f, -0.0928f),
		{{{13.9f, 5.3f, 1.3f}, {16.2f, 0.0f, 0.0f}, {9.9f, 0.0f, 0.0f}},
			{{16.6f, 1.0f, 0.3f}, {16.8f, 0.0f, 0.0f}, {9.6f, 0.0f, 0.0f}},
			{{17.2f, -2.2f, -0.7f}, {17.7f, 0.0f, 0.0f}, {10.3f, 0.0f, 0.0f}},
			{{17.5f, -6.4f, -1.9f}, {18.7f, 0.0f, 0.0f}, {11.6f, 0.0f, 0.0f}},
			{{6.0f, 2.0f, -20.0f}, {12.0f, 0.0f, 0.0f}, {16.0f, 0.0f, 0.0f}}}},
	// the thumb on the slide stop
	{FVector(-8.4037f, -6.1371f, -0.7712f), FVector(0.8624f, 0.0941f, -0.4974f), FVector(0.4997f, -0.3152f, 0.8068f),
		{{{54.9f, 24.9f, 20.8f}, {4.1f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f}},
			{{46.8f, 23.8f, 17.8f}, {15.8f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f}},
			{{32.1f, 1.3f, 0.7f}, {18.5f, 0.0f, 0.0f}, {1.1f, 0.0f, 0.0f}},
			{{64.4f, 0.3f, 0.2f}, {24.6f, 0.0f, 0.0f}, {20.0f, 0.0f, 0.0f}},
			{{-9.2f, 30.4f, 9.9f}, {18.6f, 0.0f, 0.0f}, {-12.0f, 0.0f, 0.0f}}}}};

FQuat FrameOf(const FGrip& G)
{
	return FRotationMatrix::MakeFromXY(G.Finger, G.Thumb).ToQuat();
}

// Up the well. The magazine slides along it.
FVector Down(double Cm)
{
	return FVector(-TD::Gear::GripRakeTan * Cm, 0.0, -Cm);
}

// One way of holding, in camera space; what goes with the magazine moves along the well with it.
FTransform Place(TD::Gear::LeftHand Which, const TD::Gear::PistolPicture& P, const FTransform& Gun)
{
	const FGrip& G = Left[static_cast<int32>(Which)];
	const FTransform Hand(FrameOf(G), G.Wrist);
	if (Which == TD::Gear::LeftHand::Belt)
	{
		return Hand;
	}
	const bool bWithMagazine = Which == TD::Gear::LeftHand::Clip || Which == TD::Gear::LeftHand::Push;
	return Hand * FTransform(bWithMagazine ? Down(P.DownCm + P.Back) : FVector::ZeroVector) * Gun;
}
}

FHandPose LeftHand(const TD::Gear::PistolPicture& P, const FTransform& Gun)
{
	const FTransform A = Place(P.From, P, Gun), B = Place(P.To, P, Gun);
	const float Way = static_cast<float>(P.Way);
	FHandPose Out;
	Out.Wrist = FMath::Lerp(A.GetLocation(), B.GetLocation(), Way) - FVector(0.0, P.ArcOut, P.ArcDown);
	Out.Frame = FQuat::Slerp(A.GetRotation(), B.GetRotation(), Way);
	const FGrip& From = Left[static_cast<int32>(P.From)];
	const FGrip& To = Left[static_cast<int32>(P.To)];
	for (int32 K = 0; K < 5; ++K)
	{
		for (int32 J = 0; J < 3; ++J)
		{
			for (int32 I = 0; I < 3; ++I)
			{
				Out.Angles[K][J][I] = FMath::Lerp(From.Angles[K][J][I], To.Angles[K][J][I], Way);
			}
		}
	}
	const float Press = static_cast<float>(P.Slide);     // the thumb pushes the slide stop down
	Out.Angles[4][0][0] += 6.f * Press;
	Out.Angles[4][0][1] -= 6.f * Press;
	return Out;
}

FHandPose RightHand(const TD::Gear::PistolPicture& P, const FTransform& Gun)
{
	const FTransform Hand = FTransform(FrameOf(Right), Right.Wrist) * Gun;
	FHandPose Out;
	Out.Wrist = Hand.GetLocation();
	Out.Frame = Hand.GetRotation();
	FMemory::Memcpy(Out.Angles, Right.Angles, sizeof(Out.Angles));
	const float Press = static_cast<float>(P.Button);    // the thumb goes down to the magazine catch
	Out.Angles[4][0][0] += 8.f * Press;
	Out.Angles[4][0][1] -= 14.f * Press;
	Out.Angles[4][1][0] += 16.f * Press;
	Out.Angles[4][2][0] += 18.f * Press;
	return Out;
}

FTransform Magazine(const TD::Gear::PistolPicture& P, const FTransform& Gun)
{
	if (P.Magazine == TD::Gear::MagazineIs::InHand)
	{
		const FGrip& G = Left[static_cast<int32>(TD::Gear::LeftHand::Clip)];
		const FHandPose Hand = LeftHand(P, Gun);
		return FTransform(FrameOf(G), G.Wrist).Inverse() * FTransform(Hand.Frame, Hand.Wrist);
	}
	return FTransform(Down(P.DownCm)) * Gun;
}
}
