#include "TDMission13.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace TD::Mission::Court13
{
namespace Detail
{
inline std::string Whole(double V) { return std::to_string(static_cast<int>(std::lround(V))); }

inline std::string OneDecimal(double V)
{
	char Buf[32];
	std::snprintf(Buf, sizeof(Buf), "%.1f", V);
	return std::string(Buf);
}

inline std::string LowerAscii(const std::string& S)
{
	std::string Out = S;
	for (char& C : Out)
	{
		if (C >= 'A' && C <= 'Z')
		{
			C = static_cast<char>(C + ('a' - 'A'));
		}
	}
	return Out;
}

inline int HelpVariant(Step Now, const Input& In)
{
	if (Now == Step::Lift)
	{
		return In.bWardrobeUp ? 1 : 0;
	}
	if (Now == Step::Line)
	{
		if (!In.bLinePulledIn) { return 0; }
		if (In.AnchorsSlung >= 2) { return 3; }
		return In.AnchorsSlung > 0 ? 2 : 1;
	}
	return 0;
}
}  // namespace Detail

double StepFlammableLel(double CurrentLel, bool bLeaking, double RisePerMinute, double FallPerMinute, double MaxLel, double DtSeconds)
{
	const double Cap = (std::max)(0.0, MaxLel);
	const double Dt = (std::max)(0.0, DtSeconds);
	const double RatePerSec = bLeaking ? ((std::max)(0.0, RisePerMinute) / 60.0) : -((std::max)(0.0, FallPerMinute) / 60.0);
	return std::clamp(CurrentLel + RatePerSec * Dt, 0.0, Cap);
}

int FlammableAlarmLevel(double LelPercent)
{
	if (LelPercent >= 20.0) { return 2; }
	if (LelPercent >= 10.0) { return 1; }
	return 0;
}

std::string DescribeCallAnswer(const Point3& PlayerM, const Point3& LookDir2D, const Point3& TargetM, double HearMetres, int FloorsBetween)
{
	const double Dx = TargetM.X - PlayerM.X;
	const double Dy = TargetM.Y - PlayerM.Y;
	const double Dz = TargetM.Z - PlayerM.Z;
	const double Dist = std::sqrt(Dx * Dx + Dy * Dy + Dz * Dz);

	const char* Vert = "Level with you";
	if (Dz < -1.5)
	{
		Vert = "Below you";
	}
	else if (Dz > 1.5)
	{
		Vert = "Above you";
	}

	double Lx = LookDir2D.X;
	double Ly = LookDir2D.Y;
	const double LLen = std::hypot(Lx, Ly);
	if (LLen > 1e-6)
	{
		Lx /= LLen;
		Ly /= LLen;
	}
	else
	{
		Lx = 1.0;
		Ly = 0.0;
	}
	// Unreal 2D: +X forward, +Y right -> Right2D of (Lx, Ly) is (-Ly, Lx).
	const double FlatDist = std::hypot(Dx, Dy);
	const char* Horiz = "ahead";
	if (FlatDist > 0.25)
	{
		const double Ux = Dx / FlatDist;
		const double Uy = Dy / FlatDist;
		const double Fwd = Ux * Lx + Uy * Ly;
		const double Right = Ux * (-Ly) + Uy * Lx;
		if (Fwd >= 0.70710678)
		{
			Horiz = "ahead";
		}
		else if (Fwd <= -0.70710678)
		{
			Horiz = "behind";
		}
		else
		{
			Horiz = Right >= 0.0 ? "to the right" : "to the left";
		}
	}

	const double EffectiveDist = Dist + (std::max)(0, FloorsBetween) * 2.5;
	const double Reach = (std::max)(1.0, HearMetres);
	const char* Loudness = "faint";
	if (EffectiveDist <= Reach * 0.28 && FloorsBetween <= 1)
	{
		Loudness = "close";
	}
	else if (EffectiveDist <= Reach * 0.62)
	{
		Loudness = "clear";
	}
	return std::string("Three knocks. ") + Vert + ", " + Horiz + ", " + Loudness + ".";
}

StretcherStepResult StepStretcherLower(StretcherState& State, double DtSeconds, double Throttle01, double LengthMetres,
	const std::vector<double>& Rubs, const StretcherTuning& Tuning)
{
	StretcherStepResult Res;
	if (State.bLanded || DtSeconds <= 0.0)
	{
		return Res;
	}
	const double Len = (std::max)(0.5, LengthMetres);
	const double SubDt = 1.0 / 120.0;
	double Left = std::min(DtSeconds, 60.0);

	while (Left > 1e-9 && !State.bLanded)
	{
		const double H = std::min(Left, SubDt);
		Left -= H;
		State.Time += H;

		const double PrevSpeed = State.SpeedMps;
		if (State.KnockPauseLeft > 0.0)
		{
			State.KnockPauseLeft = (std::max)(0.0, State.KnockPauseLeft - H);
			State.SpeedMps = 0.0;
		}
		else
		{
			const double Want = std::clamp(Throttle01, 0.0, 1.0) * Tuning.TopSpeedMps;
			if (Want >= State.SpeedMps)
			{
				const double Accel = Tuning.TopSpeedMps / (std::max)(0.05, Tuning.AccelTimeS);
				State.SpeedMps = std::min(Want, State.SpeedMps + Accel * H);
			}
			else
			{
				const double Decel = Tuning.TopSpeedMps / (std::max)(0.05, Tuning.StopTimeS);
				State.SpeedMps = (std::max)(Want, State.SpeedMps - Decel * H);
			}
		}

		const double LineAccel = (State.SpeedMps - PrevSpeed) / H;
		const double PrevU = State.Progress01;
		double NextU = std::min(1.0, PrevU + (State.SpeedMps * H) / Len);

		if (State.KnockPauseLeft <= 0.0)
		{
			for (double Rub : Rubs)
			{
				if (Rub > 0.0 && Rub < 1.0 && PrevU < Rub && NextU >= Rub && State.SpeedMps > Tuning.RubMaxSpeedMps)
				{
					NextU = Rub;
					State.SpeedMps = 0.0;
					State.KnockPauseLeft = Tuning.KnockHoldS;
					State.SwingVelRad += (State.SwingRad >= 0.0 ? 1.0 : -1.0) * 0.85;
					Res.bKnocked = true;
					break;
				}
			}
		}
		State.Progress01 = NextU;

		if (!State.bHalfwayPassed && State.Progress01 >= 0.5)
		{
			State.bHalfwayPassed = true;
			Res.bHalfwayJustNow = true;
		}
		if (State.Progress01 >= 1.0)
		{
			State.Progress01 = 1.0;
			State.SpeedMps = 0.0;
			State.bLanded = true;
			Res.bLandedJustNow = true;
		}

		// Damped pendulum driven by starting/stopping acceleration and gentle wind.
		const double L = (std::max)(0.25, Tuning.BridleLengthM);
		const double Omega = std::sqrt(Tuning.GravityMps2 / L);
		const double Wind = Tuning.WindRadPerSec2 * (std::sin(State.Time * 1.35) + 0.45 * std::sin(State.Time * 2.4 + 0.7));
		const double AngularAccel = -(Tuning.GravityMps2 / L) * std::sin(State.SwingRad)
			- 2.0 * Tuning.DampingRatio * Omega * State.SwingVelRad
			- (LineAccel / L) * 0.55 * std::cos(State.SwingRad)
			+ Wind;
		State.SwingVelRad += AngularAccel * H;
		State.SwingRad = std::clamp(State.SwingRad + State.SwingVelRad * H, -0.45, 0.45);
	}
	return Res;
}

std::string StretcherHudLine(const StretcherState& State, double LengthMetres)
{
	const double LeftM = (std::max)(0.0, (1.0 - State.Progress01) * (std::max)(0.0, LengthMetres));
	return "Lowering " + Detail::OneDecimal(State.SpeedMps) + " m/s, " + Detail::Whole(LeftM) + " m to go";
}

bool Mission::IsDone(const Input& In) const
{
	switch (Now)
	{
	case Step::Roof: return In.bOnRope && In.BelowRoofM >= T.DoneBelowRoofM;
	case Step::Search: return In.bHeardKnocks && In.bInFlat;
	case Step::Gas: return In.bCockShut && In.bPowerOff && In.LelAtAna < T.SafeLelPercent;
	case Step::Ana: return In.bAnaTalked;
	case Step::Crib: return In.bBlockSet;
	case Step::Lift: return In.bWardrobeUp && In.bPulledClear;
	case Step::Line: return In.bLinePulledIn && In.AnchorsSlung >= T.AnchorsNeeded && In.bStretcherHere;
	case Step::StrapIn: return In.bStrappedIn;
	case Step::Lower: return In.bStretcherLanded;
	case Step::Out: return In.bRodeOut;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	Now = Next;
	Clock = 0.0;
	HelpIn = 0.0;
	HelpFor = 0;

	if (Next == Step::Gas && !bSentGas)
	{
		bSentGas = true;
		Out.push_back({CueKind::Radio, "M13_Moss_Gas", "", 0.0});
	}
	else if (Next == Step::Out)
	{
		Out.push_back({CueKind::Radio, "M13_Ruiz_GotHer", "", 0.0});
		Out.push_back({CueKind::Creep, "", "", 1.0});
		Out.push_back({CueKind::Radio, "M13_Moss_Out", "", 0.0});
	}
	else if (Next == Step::Done)
	{
		Out.push_back({CueKind::Done, "", "", 0.0});
	}
}

Cue Mission::Help(const Input& In) const
{
	const int V = Detail::HelpVariant(Now, In);
	switch (Now)
	{
	case Step::Roof:
		return {CueKind::Prompt, "Clip in and go over the back", "Hold X to clip in and go over the back", 0.0};
	case Step::Search:
		return {CueKind::Prompt, "Stop at a floor and call: H. Then listen", "Stop at a floor and call: hold D-pad left. Then listen", 0.0};
	case Step::Gas:
		return {CueKind::Prompt, "Shut the gas cock and switch off the fuse board once the meter drops under 10 %", "", 0.0};
	case Step::Ana:
		return {CueKind::Prompt, "Talk to Ana Kowalczyk", "", 0.0};
	case Step::Crib:
		return {CueKind::Prompt, "Set the block under the edge first", "", 0.0};
	case Step::Lift:
		return V == 0
			? Cue{CueKind::Prompt, "Lift the wardrobe off her legs: hold E", "Lift the wardrobe off her legs: hold X", 0.0}
			: Cue{CueKind::Prompt, "Pull Ana clear", "", 0.0};
	case Step::Line:
		if (V == 0) { return {CueKind::Prompt, "Pull in the line from the rope team", "", 0.0}; }
		if (V == 1) { return {CueKind::Prompt, "Tie it to two things you'd trust. Check them first", "", 0.0}; }
		if (V == 2) { return {CueKind::Prompt, "One is on. Find a second anchor on something else", "", 0.0}; }
		return {CueKind::Prompt, "", "", 0.0};   // stretcher is coming up the face
	case Step::StrapIn:
		return {CueKind::Prompt, "Strap her in", "", 0.0};
	case Step::Lower:
		return {CueKind::Prompt, "Hold E to lower the stretcher; ease off for the corners", "Squeeze RT to lower the stretcher; ease off for the corners", 0.0};
	case Step::Out:
		return {CueKind::Prompt, "Clip to the line and get out", "", 0.0};
	default:
		return {CueKind::Prompt, "", "", 0.0};
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	Clock += Dt;

	if (!bStarted && Clock >= T.StartDelay)
	{
		bStarted = true;
		if (Now == Step::Roof)
		{
			Out.push_back({CueKind::Radio, "M13_Moss_01", "", 0.0});
			Out.push_back({CueKind::Radio, "M13_Ruiz_01", "", 0.0});
		}
	}

	// Side radio lines that can trigger in any exploration order, once each:
	if (In.bCalledAny && !bSentListen)
	{
		bSentListen = true;
		Out.push_back({CueKind::Radio, "M13_Moss_Listen", "", 0.0});
	}
	if (In.bCalledFloor5 && !bSentHollis)
	{
		bSentHollis = true;
		Out.push_back({CueKind::Radio, "M13_Moss_Hollis", "", 0.0});
	}
	if (In.bCalledFloor3 && !bSentFerreira)
	{
		bSentFerreira = true;
		Out.push_back({CueKind::Radio, "M13_Moss_Ferreira", "", 0.0});
	}
	if (In.bDummySeen && !bSentDummy)
	{
		bSentDummy = true;
		Out.push_back({CueKind::Radio, "M13_Eli_Dummy", "", 0.0});
	}
	if (In.bHeardFirstCall && !bSentHeard)
	{
		bSentHeard = true;
		Out.push_back({CueKind::Radio, "M13_Eli_Heard", "", 0.0});
	}
	if (In.bWardrobeUp && !bSentLiftCreep)
	{
		bSentLiftCreep = true;
		Out.push_back({CueKind::Creep, "", "", 0.8});
	}
	if (In.bStretcherHalf && !bSentHalf)
	{
		bSentHalf = true;
		Out.push_back({CueKind::Radio, "M13_Ana_Half", "", 0.0});
	}

	while (IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
	}

	if (Now == Step::Roof && !bStarted)
	{
		return Out;
	}
	const int V = Detail::HelpVariant(Now, In);
	if (V != HelpFor)
	{
		HelpFor = V;
		HelpIn = 0.0;
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !In.bBusy)
	{
		HelpIn = T.RemindEvery;
		const Cue C = Help(In);
		if (!C.Text.empty())
		{
			Out.push_back(C);
		}
	}
	return Out;
}

void Mission::SetStepForGoto(Step Target)
{
	Now = Target;
	Clock = T.StartDelay + 0.1;
	HelpIn = 0.0;
	HelpFor = 0;
	bStarted = Target != Step::Roof;
	if (Target == Step::Roof)
	{
		Clock = 0.0;
	}
	bSentGas = Target > Step::Gas;
	bSentLiftCreep = Target > Step::Lift;
	bSentHalf = Target > Step::Lower;
}

std::string FuseRefusalLine(double LelPercent)
{
	return "Not with the meter at " + Detail::Whole(LelPercent) + " %. A switch is a spark.";
}

const char* StepName(Step S)
{
	switch (S)
	{
	case Step::Roof: return "roof";
	case Step::Search: return "search";
	case Step::Gas: return "gas";
	case Step::Ana: return "ana";
	case Step::Crib: return "crib";
	case Step::Lift: return "lift";
	case Step::Line: return "line";
	case Step::StrapIn: return "strapin";
	case Step::Lower: return "lower";
	case Step::Out: return "out";
	case Step::Done: return "done";
	}
	return "?";
}

bool ParseStep(const std::string& Name, Step& OutStep)
{
	const std::string L = Detail::LowerAscii(Name);
	const Step All[] = {Step::Roof, Step::Search, Step::Gas, Step::Ana, Step::Crib, Step::Lift, Step::Line, Step::StrapIn, Step::Lower, Step::Out, Step::Done};
	for (Step S : All)
	{
		if (L == StepName(S))
		{
			OutStep = S;
			return true;
		}
	}
	if (L == "strap_in" || L == "strap") { OutStep = Step::StrapIn; return true; }
	return false;
}
}  // namespace TD::Mission::Court13
