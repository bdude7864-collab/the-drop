// THE DROP - injury model. See TDInjury.h.
#include "TDInjury.h"

#include <algorithm>
#include <cmath>

namespace TD::Body
{
Severity Classify(double Value, double Jolt, double Minor, double Serious, double Critical, double Fatal)
{
	if (!(Value >= Jolt)) { return Severity::None; }   // also NaN
	if (Value < Minor) { return Severity::Jolt; }
	if (Value < Serious) { return Severity::Minor; }
	if (Value < Critical) { return Severity::Serious; }
	if (Value < Fatal) { return Severity::Critical; }
	return Severity::Fatal;
}

double WindedSecondsFor(Severity S)
{
	switch (S)
	{
	case Severity::Jolt: return 1.5;
	case Severity::Minor: return 3.0;
	case Severity::Serious: return 6.0;
	case Severity::Critical: return 15.0;
	default: return 0.0;
	}
}

Severity Condition::Land(double ImpactSpeedMps, double SurfaceHardness)
{
	const double Effective = ImpactSpeedMps * std::clamp(SurfaceHardness, 0.3, 1.5);
	const Thresholds& T = Limits;
	return Add(Classify(Effective, T.LandJolt, T.LandMinor, T.LandSerious, T.LandCritical, T.LandFatal), Cause::Landing);
}

Severity Condition::SwingInto(double SpeedIntoRockMps)
{
	const Thresholds& T = Limits;
	return Add(Classify(SpeedIntoRockMps, T.SwingJolt, T.SwingMinor, T.SwingSerious, T.SwingCritical, T.SwingFatal), Cause::SwingIntoRock);
}

Severity Condition::Catch(double PeakForceN)
{
	const Thresholds& T = Limits;
	return Add(Classify(PeakForceN, T.CatchJolt, T.CatchMinor, T.CatchSerious, T.CatchCritical, T.CatchFatal), Cause::RopeCatch);
}

Severity Condition::CutBy(double SpeedIntoGlassMps)
{
	const Thresholds& T = Limits;
	return Add(Classify(SpeedIntoGlassMps, T.GlassJolt, T.GlassMinor, T.GlassSerious, T.GlassCritical, T.GlassFatal), Cause::GlassCut);
}

Severity Injury::Now() const
{
	if (!bTreated || Taken == Severity::Fatal)
	{
		return Taken;
	}
	return static_cast<Severity>(static_cast<int>(Taken) - 1);
}

Severity Condition::Add(Severity S, Cause From)
{
	LastWinded = WindedSecondsFor(S);
	if (S == Severity::None || IsDead())
	{
		return S;
	}
	if (S >= Severity::Minor)
	{
		// A second critical injury on top of one already there is more than a body survives down here.
		if (S == Severity::Critical && Worst == Severity::Critical)
		{
			S = Severity::Fatal;
		}
		Injuries.push_back({S, From, false});
	}
	else
	{
		bWinded = true;
	}
	Recount();
	return S;
}

void Condition::Recount()
{
	Worst = bWinded ? Severity::Jolt : Severity::None;
	Count = 0;
	for (const Injury& I : Injuries)
	{
		const Severity N = I.Now();
		Worst = (std::max)(Worst, N);
		Count += N >= Severity::Minor ? 1 : 0;
	}
}

const Injury* Condition::NextToTreat() const
{
	if (IsDead())
	{
		return nullptr;
	}
	const Injury* Pick = nullptr;
	for (const Injury& I : Injuries)
	{
		if (!I.bTreated && (Pick == nullptr || I.Taken >= Pick->Taken))
		{
			Pick = &I;
		}
	}
	return Pick;
}

Treatment Condition::Treat()
{
	Treatment T;
	const Injury* Next = NextToTreat();
	if (Next == nullptr)
	{
		return T;
	}
	Injury* Pick = &Injuries[static_cast<std::size_t>(Next - Injuries.data())];
	T.bDone = true;
	T.Was = Pick->Taken;
	T.From = Pick->From;
	Pick->bTreated = true;
	T.Now = Pick->Now();
	Recount();
	return T;
}

Effects Condition::GetEffects() const
{
	Effects E;
	E.WindedSeconds = LastWinded;
	switch (Worst)
	{
	case Severity::Minor: E.MoveSpeed = 0.85; E.ClimbRate = 0.90; E.RigTime = 1.10; break;
	case Severity::Serious: E.MoveSpeed = 0.60; E.ClimbRate = 0.70; E.RigTime = 1.30; break;
	case Severity::Critical: E.MoveSpeed = 0.35; E.ClimbRate = 0.45; E.RigTime = 1.60; break;
	case Severity::Fatal: E.MoveSpeed = 0.0; E.ClimbRate = 0.0; E.RigTime = 1.0; E.bDead = true; return E;
	default: break;
	}
	// Each further lasting injury on top of the worst one takes a little more out of you.
	const double Extra = std::pow(0.95, (std::max)(0, Count - 1));
	E.MoveSpeed *= Extra;
	E.ClimbRate *= Extra;
	E.RigTime /= Extra;
	return E;
}

void Condition::Reset()
{
	Injuries.clear();
	bWinded = false;
	Worst = Severity::None;
	Count = 0;
	LastWinded = 0.0;
}

const char* SeverityLabel(Severity S)
{
	switch (S)
	{
	case Severity::Jolt: return "winded";
	case Severity::Minor: return "minor injury";
	case Severity::Serious: return "serious injury";
	case Severity::Critical: return "critical injury";
	case Severity::Fatal: return "fatal";
	default: return "unhurt";
	}
}

const char* CauseLabel(Cause C)
{
	switch (C)
	{
	case Cause::Landing: return "landing";
	case Cause::SwingIntoRock: return "swung into the rock";
	case Cause::RopeCatch: return "the rope caught a fall";
	case Cause::GlassCut: return "went through window glass";
	case Cause::Glim: return "knocked down by a Glim";
	case Cause::Shock: return "shocked by a live cable";
	case Cause::Rock: return "hit by a falling stone";
	default: return "";
	}
}
const char* InjuryLabel(Severity S, Cause C)
{
	const int Step = S <= Severity::Minor ? 0 : S == Severity::Serious ? 1 : 2;
	switch (C)
	{
	case Cause::Landing: { const char* L[] = {"sprained ankle", "broken leg", "shattered legs and pelvis"}; return L[Step]; }
	case Cause::SwingIntoRock: { const char* L[] = {"bruised ribs", "cracked ribs", "broken ribs and collarbone"}; return L[Step]; }
	case Cause::RopeCatch: { const char* L[] = {"harness bruising", "cracked ribs", "crushed chest"}; return L[Step]; }
	case Cause::GlassCut: { const char* L[] = {"cut hands", "deep cuts to the forearms", "a cut artery"}; return L[Step]; }
	case Cause::Glim: { const char* L[] = {"wrenched shoulder", "dislocated shoulder", "dislocated shoulder and broken arm"}; return L[Step]; }
	case Cause::Shock: { const char* L[] = {"burned hands", "burned hands and forearm", "severe electrical burns"}; return L[Step]; }
	case Cause::Rock: { const char* L[] = {"bruised shoulder", "cracked collarbone", "broken shoulder"}; return L[Step]; }
	default: return "injury";
	}
}
} // namespace TD::Body
