// THE DROP - pistol tests: the magazine, reloading, how the aim wanders, what a shot hits.
#include "../Source/TheDrop/Gear/TDPistol.h"
#include "../Source/TheDrop/Gear/TDPistolMoves.h"
#include "../Source/TheDrop/Inventory/TDWorkbench.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

using namespace TD::Gear;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

void Run(Pistol& P, double Seconds)
{
	for (double T = 0.0; T < Seconds; T += 0.01)
	{
		P.Tick(0.01);
	}
}

void TestMagazine()
{
	Pistol P;
	P.SetMagazine(10);
	const bool bHolstered = P.Fire() == FireResult::NotReady;
	P.Draw();
	Run(P, 0.3);
	const bool bDrawing = P.Fire() == FireResult::NotReady;
	Run(P, 0.4);
	int Fired = 0;
	bool bTooSoon = false;
	for (int I = 0; I < 12; ++I)
	{
		if (P.Fire() == FireResult::Fired)
		{
			++Fired;
			bTooSoon = bTooSoon || P.Fire() == FireResult::TooSoon;
		}
		Run(P, 0.31);
	}
	const bool bEmpty = P.Fire() == FireResult::Empty;
	char B[160];
	std::snprintf(B, sizeof B, "%d fired of 12 pulls, %d left; holstered %d, drawing %d, too soon %d, dry %d", Fired, P.InMagazine(),
		bHolstered, bDrawing, bTooSoon, bEmpty);
	Report("p1 ten rounds, one at a time, then a dry click; nothing from the holster", Fired == 10 && P.InMagazine() == 0
		&& bHolstered && bDrawing && bTooSoon && bEmpty, B);
}

void TestReload()
{
	Pistol P;
	P.Draw();
	Run(P, 0.7);
	const int None = P.StartReload(0);
	const int Take = P.StartReload(4);
	int Loaded = 0;
	double T = 0.0;
	for (; T < 5.0 && Loaded == 0; T += 0.01)
	{
		Loaded = P.Tick(0.01);
	}
	// a reload dropped half way takes nothing
	Pistol Q;
	Q.Draw();
	Run(Q, 0.7);
	Q.StartReload(10);
	Run(Q, 1.0);
	Q.Holster();
	int Late = 0;
	for (int I = 0; I < 400; ++I)
	{
		Late += Q.Tick(0.01);
	}
	// a full magazine doesn't reload
	Pistol R;
	R.SetMagazine(10);
	R.Draw();
	Run(R, 0.7);
	char B[160];
	std::snprintf(B, sizeof B, "no spares %d; 4 spares: takes %d, in after %.1f s, magazine %d; holstered half way %d; full %d", None, Take,
		T, P.InMagazine(), Late, R.StartReload(5));
	Report("p2 a reload takes what there is, when it's done; dropped half way it takes nothing", None == 0 && Take == 4 && Loaded == 4
		&& std::fabs(T - P.Spec.ReloadSeconds) < 0.05 && P.InMagazine() == 4 && Late == 0 && Q.InMagazine() == 0 && R.StartReload(5) == 0, B);
}

void TestSpread()
{
	Pistol P;
	P.SetMagazine(10);
	P.Draw();
	Run(P, 0.7);
	const double Rest = P.Spread(true, false);
	const double Dark = P.Spread(false, false);
	const double Winded = P.Spread(true, true);
	P.Fire();
	const double Kicked = P.Spread(true, false);
	Run(P, 0.6);
	const double Settled = P.Spread(true, false);
	// the bench: grip and glow sights
	TD::Craft::Done Both{};
	Both[TD::Craft::UpgradeIndex("PistolGrip")] = true;
	Both[TD::Craft::UpgradeIndex("PistolSights")] = true;
	const TD::Craft::PistolTuning Tune = TD::Craft::PistolFor(Both);
	Pistol Q;
	Q.Spec.SwayDegrees *= Tune.Sway;
	Q.Spec.bGlowSights = Tune.bGlowSights;
	char B[200];
	std::snprintf(B, sizeof B, "at rest %.1f deg, dark %.1f, winded %.1f, after a shot %.1f, settled %.1f; with grip and sights: %.2f, dark %.2f",
		Rest, Dark, Winded, Kicked, Settled, Q.Spread(true, false), Q.Spread(false, false));
	Report("p3 the aim wanders: more in the dark, winded and after a shot; the bench steadies it", Rest == 1.6 && Dark == 3.2
		&& Winded == 3.2 && std::fabs(Kicked - 3.8) < 1e-9 && Settled == Rest && std::fabs(Q.Spread(true, false) - 0.96) < 1e-9
		&& Q.Spread(false, false) == Q.Spread(true, false), B);
}

void TestHit()
{
	// a Glim 2 m long lying across the shot 8 m off, 0.38 m thick
	const double A[3] = {8, -1, 0.3}, Bq[3] = {8, 1, 0.3};
	const double O[3] = {0, 0, 0.3};
	const double At[3] = {1, 0, 0};
	const double Len = std::sqrt(1.0 + 0.2 * 0.2);
	const double Wide[3] = {1 / Len, 0.2 / Len, 0};      // 1.6 m aside at 8 m
	const double Back[3] = {-1, 0, 0};
	double D1 = 0, D2 = 0;
	const bool bHit = ShotHitsBody(O, At, A, Bq, 0.38, 60, D1);
	const bool bWide = ShotHitsBody(O, Wide, A, Bq, 0.38, 60, D2);
	const bool bBehind = ShotHitsBody(O, Back, A, Bq, 0.38, 60, D2);
	const bool bShort = ShotHitsBody(O, At, A, Bq, 0.38, 5, D2);
	const double End[3] = {1 / std::sqrt(1 + 0.11 * 0.11), 0.11 / std::sqrt(1 + 0.11 * 0.11), 0};   // 0.88 m aside: its tail end
	const bool bTail = ShotHitsBody(O, End, A, Bq, 0.38, 60, D2);
	char B[160];
	std::snprintf(B, sizeof B, "square on %d at %.1f m; its tail end %d; 1.6 m wide %d; behind you %d; out of range %d", bHit, D1, bTail,
		bWide, bBehind, bShort);
	Report("p4 a shot hits the body it passes through, not one beside, behind or beyond it", bHit && std::fabs(D1 - 8.0) < 0.01
		&& bTail && !bWide && !bBehind && !bShort, B);
}

void TestBadTime()
{
	Pistol P;
	P.SetMagazine(3);
	P.Draw();
	P.Tick(-5.0);
	const bool bStillDrawing = P.GetState() == PistolState::Drawing;
	P.Tick(100.0);
	P.Tick(0.0);
	const bool bReady = P.GetState() == PistolState::Ready && P.Fire() == FireResult::Fired;
	P.StartReload(50);
	const int Loaded = P.Tick(1000.0);
	char B[120];
	std::snprintf(B, sizeof B, "negative time waits %d; a huge frame readies it %d; reload loads %d to %d", bStillDrawing, bReady, Loaded,
		P.InMagazine());
	Report("p5 bad frame times are safe; the magazine never overfills", bStillDrawing && bReady && Loaded == 8 && P.InMagazine() == 10, B);
}

double Far(const GunOffset& A, const GunOffset& B)
{
	return std::sqrt((A.X - B.X) * (A.X - B.X) + (A.Y - B.Y) * (A.Y - B.Y) + (A.Z - B.Z) * (A.Z - B.Z));
}

double Turned(const GunOffset& A, const GunOffset& B)
{
	return (std::max)({std::fabs(A.Pitch - B.Pitch), std::fabs(A.Yaw - B.Yaw), std::fabs(A.Roll - B.Roll)});
}

bool AtRest(const PistolPicture& P)
{
	return Far(P.Gun, GunOffset{}) < 1e-6 && Turned(P.Gun, GunOffset{}) < 1e-6 && P.Magazine == MagazineIs::InGun && P.DownCm == 0.0
		&& (P.Way == 0.0 ? P.From : P.To) == LeftHand::Grip && P.Button == 0.0 && P.Slide == 0.0;
}

// A reload, looked at a thousand times a second: nothing jumps, and things happen in the order they have to.
void TestReloadMoves(bool bSlideBack)
{
	const ReloadTimes K = TimesOf(bSlideBack);
	const bool bOrder = 0.0 < K.Catch && K.Catch < K.Clear && K.Clear < K.Meet && K.Meet < K.Home && K.Home < K.End
		&& (bSlideBack ? K.Home < K.SlideGo && K.SlideGo < K.End : K.SlideGo == 0.0);
	double Fastest = 0.0, Spin = 0.0, Slip = 0.0;
	int BadLeg = 0, Backwards = 0, Legs = 0, TwoAtOnce = 0;
	bool bOldOut = false, bDropped = false, bCarried = false;
	PistolPicture Last = ReloadAt(0.0, bSlideBack);
	const bool bStart = AtRest(Last), bEnd = AtRest(ReloadAt(K.End, bSlideBack)), bPast = AtRest(ReloadAt(50.0, bSlideBack));
	for (int I = 1; I <= static_cast<int>(K.End * 1000.0); ++I)
	{
		const double T = I * 0.001;
		const PistolPicture P = ReloadAt(T, bSlideBack);
		Fastest = (std::max)(Fastest, Far(P.Gun, Last.Gun) / 0.001);
		Spin = (std::max)(Spin, Turned(P.Gun, Last.Gun) / 0.001);
		if (P.From != Last.From || P.To != Last.To)
		{
			++Legs;
			// the hand sets out from where it has arrived
			BadLeg += (I > 1 && Last.Way > 0.0 && (P.From != Last.To || Last.Way < 0.999)) || P.Way > 0.01;
		}
		else
		{
			Backwards += P.Way < Last.Way - 1e-12;
		}
		if (P.Magazine == Last.Magazine && P.Magazine == MagazineIs::InGun)
		{
			Slip = (std::max)(Slip, std::fabs(P.DownCm - Last.DownCm) / 0.001);
		}
		bDropped |= P.Magazine == MagazineIs::Dropped;
		bCarried |= P.Magazine == MagazineIs::InHand && T < K.Meet - 0.6;
		bOldOut |= P.Magazine != MagazineIs::InGun;
		// a second one is never in the well with the first: it comes in at the mouth, after the old one is out
		TwoAtOnce += P.Magazine == MagazineIs::InGun && Last.Magazine != MagazineIs::InGun && (!bOldOut || P.DownCm < WellCm);
		Last = P;
	}
	const PistolPicture Home = ReloadAt(K.Home, bSlideBack), Before = ReloadAt(K.Home - 0.05, bSlideBack);
	const bool bHome = Home.DownCm == 0.0 && Before.DownCm > 1.0 && Home.To == LeftHand::Push && Home.Way > 0.999;
	char B[260];
	std::snprintf(B, sizeof B, "%.1f s; the gun moves %.0f cm/s at most and turns %.0f deg/s, the magazine %.0f cm/s; %d legs, %d bad, %d backwards; dropped %d, carried %d",
		K.End, Fastest, Spin, Slip, Legs, BadLeg, Backwards, bDropped, bCarried);
	Report(bSlideBack ? "p6 a reload with the slide back: the empty magazine falls, the fresh one goes home, the slide runs"
		: "p7 a reload with rounds left: the old magazine is taken out by hand and kept", bOrder && bStart && bEnd && bPast && bHome && Fastest < 110.0
		&& Spin < 260.0 && Slip < 140.0 && BadLeg == 0 && Backwards == 0 && TwoAtOnce == 0 && bDropped == bSlideBack && bCarried == !bSlideBack
		&& Legs == (bSlideBack ? 5 : 6), B);
}

void TestDrawAndKick()
{
	const PistolPicture Hip = DrawAt(0.0), Up = DrawAt(1.0), Half = DrawAt(0.5);
	Pistol P;
	const double In = P.DrawProgress();
	P.Draw();
	Run(P, 0.3);
	const double Going = P.DrawProgress();
	Run(P, 0.4);
	const double Out = P.DrawProgress();
	const GunOffset Still = KickAt(-1.0), Peak = KickAt(0.035), Late = KickAt(0.45), Gone = KickAt(2.0);
	char B[200];
	std::snprintf(B, sizeof B, "hip %.0f cm down, half way %.0f, up %.1f; progress %.2f, %.2f, %.2f; the kick turns it %.1f deg and leaves %.2f", -Hip.Gun.Z, -Half.Gun.Z,
		-Up.Gun.Z, In, Going, Out, Peak.Pitch, Late.Pitch);
	Report("p8 drawing brings it up from the hip to where it shoots; a shot's kick dies away", Hip.Gun.Z < -40.0 && Half.Gun.Z > Hip.Gun.Z && Far(Up.Gun, GunOffset{}) < 1e-9
		&& Turned(Up.Gun, GunOffset{}) < 1e-9 && Up.To == LeftHand::Grip && Up.Way == 1.0 && In == 0.0 && std::fabs(Going - 0.5) < 0.03 && Out == 1.0
		&& Still.Pitch == 0.0 && Peak.Pitch > 7.0 && std::fabs(Late.Pitch) < 0.1 && Gone.Pitch == 0.0, B);
}
} // namespace

int main()
{
	TestMagazine();
	TestReload();
	TestSpread();
	TestHit();
	TestBadTime();
	TestReloadMoves(true);
	TestReloadMoves(false);
	TestDrawAndKick();
	std::printf("\n%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
