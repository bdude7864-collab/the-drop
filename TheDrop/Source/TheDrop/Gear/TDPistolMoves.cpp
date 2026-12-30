#include "TDPistolMoves.h"

#include <algorithm>
#include <cmath>

namespace TD::Gear
{
namespace
{
// 0 before A, 1 after B, slow at both ends (the way a hand moves: no jerk at either end).
double Ease(double A, double B, double T)
{
	const double U = std::clamp((T - A) / (B - A), 0.0, 1.0);
	return U * U * U * (U * (6.0 * U - 15.0) + 10.0);
}

double Mix(double A, double B, double U)
{
	return A + (B - A) * U;
}

GunOffset Mix(const GunOffset& A, const GunOffset& B, double U)
{
	return {Mix(A.X, B.X, U), Mix(A.Y, B.Y, U), Mix(A.Z, B.Z, U), Mix(A.Pitch, B.Pitch, U), Mix(A.Yaw, B.Yaw, U), Mix(A.Roll, B.Roll, U)};
}

// A knock that is over in a moment: up in the first fifth, then dying away.
double Knock(double At, double Lasts, double T)
{
	const double U = (T - At) / Lasts;
	return U <= 0.0 || U >= 1.0 ? 0.0 : U < 0.2 ? U / 0.2 : (1.0 - U) / 0.8 * (1.0 - U) / 0.8;
}

const GunOffset Hold{};
// In towards the chin, muzzle up, the well turned down and to the left, where the magazines are.
const GunOffset Work{-6.0, -1.5, 10.0, 24.0, -15.0, 32.0};
// Behind the right hip, muzzle down.
const GunOffset Holster{-34.0, 15.0, -46.0, -62.0, 6.0, 8.0};
constexpr double FallCmPerSecond2 = 760.0;   // down the well, a little slower than free fall

void Hand(PistolPicture& P, LeftHand From, LeftHand To, double A, double B, double T, double Out = 0.0, double Down = 0.0)
{
	if (T < A)
	{
		return;
	}
	P.From = From;
	P.To = To;
	P.Way = Ease(A, B, T);
	const double Arc = std::sin(3.14159265358979 * P.Way);
	P.ArcOut = Out * Arc;
	P.ArcDown = Down * Arc;
}
}

ReloadTimes TimesOf(bool bSlideBack)
{
	ReloadTimes K;
	if (bSlideBack)
	{
		K.Catch = 0.26;
		K.Clear = K.Catch + std::sqrt(2.0 * WellCm / FallCmPerSecond2);
		K.Meet = 1.38;
		K.Home = 1.98;
		K.SlideGo = 2.46;
		K.End = 3.1;
	}
	else
	{
		K.Catch = 0.5;
		K.Clear = 0.98;
		K.Meet = 2.02;
		K.Home = 2.62;
		K.SlideGo = 0.0;
		K.End = 3.4;
	}
	return K;
}

PistolPicture ReloadAt(double Seconds, bool bSlideBack)
{
	const ReloadTimes K = TimesOf(bSlideBack);
	const double T = std::clamp(Seconds, 0.0, K.End);
	PistolPicture P;

	// the gun: in, held there, out again; it gives a little when the magazine is struck home and when the slide goes
	const double OutFrom = bSlideBack ? K.SlideGo - 0.02 : K.Home + 0.12;
	P.Gun = Mix(Mix(Hold, Work, Ease(0.0, 0.46, T)), Hold, Ease(OutFrom, K.End - 0.04, T));
	const double In = Ease(0.0, 0.46, T) * (1.0 - Ease(OutFrom, K.End - 0.04, T));
	P.Gun.Z += In * 0.35 * std::sin(2.3 * T) - 0.5 * Knock(K.Meet - 0.02, 0.22, T) * 0.4;      // a hand never quite still; the magazine finds the well
	P.Gun.Roll += In * 1.6 * std::sin(1.7 * T + 0.6);
	const double Struck = Knock(K.Home - 0.02, 0.26, T);
	P.Gun.Z += 1.1 * Struck;
	P.Gun.Pitch += 3.0 * Struck;
	if (bSlideBack)
	{
		const double Ran = Knock(K.SlideGo, 0.22, T);
		P.Gun.X += 0.5 * Ran;
		P.Gun.Pitch -= 2.6 * Ran;
	}

	// the right thumb on the catch
	P.Button = Ease(K.Catch - 0.12, K.Catch, T) * (1.0 - Ease(K.Catch + 0.10, K.Catch + 0.30, T));

	// the left hand and the magazine
	if (bSlideBack)
	{
		Hand(P, LeftHand::Grip, LeftHand::Belt, 0.04, 0.56, T, 5.0, 0.0);
	}
	else
	{
		Hand(P, LeftHand::Grip, LeftHand::Push, 0.04, 0.44, T, 5.0, 3.0);
		Hand(P, LeftHand::Push, LeftHand::Clip, 0.62, 0.86, T);
		Hand(P, LeftHand::Clip, LeftHand::Belt, K.Clear, 1.42, T, 3.0, 0.0);
	}
	const double Up = bSlideBack ? 0.86 : 1.56;
	Hand(P, LeftHand::Belt, LeftHand::Clip, Up, K.Meet - 0.06, T, 2.5, 0.0);
	const double Tap = K.Home - 0.30;        // in as far as it goes by itself; then the hand draws back and strikes
	Hand(P, LeftHand::Clip, LeftHand::Push, K.Meet + 0.08, K.Meet + 0.27, T);
	P.Back = T > Tap ? 2.4 * Ease(Tap, Tap + 0.17, T) * (1.0 - std::pow(std::clamp((T - Tap - 0.17) / 0.13, 0.0, 1.0), 2.0)) : 0.0;
	if (bSlideBack)
	{
		Hand(P, LeftHand::Push, LeftHand::Stop, K.Home + 0.05, K.SlideGo - 0.07, T, 5.0, 2.0);
		P.Slide = Ease(K.SlideGo - 0.09, K.SlideGo, T) * (1.0 - Ease(K.SlideGo + 0.05, K.SlideGo + 0.2, T));
		Hand(P, LeftHand::Stop, LeftHand::Grip, K.SlideGo + 0.08, K.End - 0.10, T, 1.0, 0.0);
	}
	else
	{
		Hand(P, LeftHand::Push, LeftHand::Grip, K.Home + 0.05, K.End - 0.14, T, 5.5, 2.5);
	}

	P.bFresh = T >= Up;
	if (T < K.Catch)
	{
		P.Magazine = MagazineIs::InGun;
	}
	else if (T < K.Clear)
	{
		// it falls by itself; or it slides into the waiting hand, which then draws it out
		P.Magazine = MagazineIs::InGun;
		P.DownCm = bSlideBack ? 0.5 * FallCmPerSecond2 * (T - K.Catch) * (T - K.Catch)
			: 1.6 * Ease(K.Catch, K.Catch + 0.12, T) + (WellCm - 1.6) * Ease(K.Catch + 0.12, K.Clear, T);
	}
	else if (T < Up)
	{
		P.Magazine = bSlideBack ? MagazineIs::Dropped : MagazineIs::InHand;
		P.DownCm = WellCm;
	}
	else if (T < K.Meet - 0.06)
	{
		P.Magazine = MagazineIs::InHand;
		P.DownCm = MeetCm;
	}
	else
	{
		P.Magazine = MagazineIs::InGun;
		const double Mouth = Mix(MeetCm, WellCm - 0.5, Ease(K.Meet - 0.06, K.Meet + 0.05, T));
		const double Far = Mix(Mouth, 1.3, Ease(K.Meet + 0.05, Tap, T));
		P.DownCm = T < K.Home - 0.035 ? Far : Mix(Far, 0.0, std::clamp((T - K.Home + 0.035) / 0.035, 0.0, 1.0));
	}
	return P;
}

PistolPicture DrawAt(double Share)
{
	const double U = std::clamp(Share, 0.0, 1.0);
	PistolPicture P;
	P.Gun = Mix(Holster, Hold, Ease(0.0, 0.92, U));
	// up first, then out: the muzzle comes level late
	P.Gun.Z = Mix(Holster.Z, Hold.Z, Ease(0.0, 0.74, U));
	P.Gun.Pitch = Mix(Holster.Pitch, Hold.Pitch, Ease(0.22, 0.96, U));
	P.From = LeftHand::Belt;
	P.To = LeftHand::Grip;
	P.Way = Ease(0.16, 0.90, U);
	P.ArcOut = 2.0 * std::sin(3.14159265358979 * P.Way);
	return P;
}

GunOffset KickAt(double Seconds)
{
	GunOffset G;
	if (Seconds < 0.0 || Seconds > 0.45)
	{
		return G;
	}
	const double Rise = Seconds < 0.035 ? Seconds / 0.035 : std::exp(-(Seconds - 0.035) / 0.075) * std::cos((Seconds - 0.035) * 9.0);
	G.X = -2.2 * Rise;
	G.Z = 0.9 * Rise;
	G.Pitch = 7.5 * Rise;
	G.Yaw = 0.8 * Rise;
	return G;
}
}
