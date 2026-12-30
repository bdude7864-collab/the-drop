#include "TDMission12.h"

#include <cmath>

namespace TD::Mission::Edge12
{
namespace Detail
{
inline std::string Whole(double V) { return std::to_string(static_cast<int>(std::lround(V))); }

// Which of a step's help texts fits what has happened so far.
inline int HelpVariant(Step Now, const Input& In)
{
	if (Now == Step::Anchors) { return In.AnchorsSlung > 0 ? 1 : 0; }
	if (Now == Step::Over) { return In.bOnRope ? 1 : 0; }
	return 0;
}
}  // namespace Detail

bool Mission::IsDone(const Input& In) const
{
	switch (Now)
	{
	case Step::Arrive: return In.bKitOffered;
	case Step::Kit: return In.bKitTaken;
	case Step::Anchors: return In.AnchorsSlung >= T.AnchorsNeeded;
	case Step::Master: return In.bTied;
	case Step::Load: return In.bLoaded;
	case Step::Edge: return In.bRollerSet;
	case Step::SayGo: return In.bGoSaid;
	case Step::Over: return In.bOnRope && In.BelowLip >= T.DoneBelowLip;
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
	if (Next == Step::SayGo)
	{
		Out.push_back({CueKind::SayGo, "M12_Ruiz_SayGo", ""});
	}
	else if (Next == Step::Done)
	{
		Out.push_back({CueKind::Radio, "M12_Moss_02", ""});
		Out.push_back({CueKind::Done, "", ""});
	}
}

Cue Mission::Help(const Input& In) const
{
	const int Variant = Detail::HelpVariant(Now, In);
	switch (Now)
	{
	case Step::Arrive:
		return {CueKind::Prompt, "Find the officer in charge: white helmet, by the fire engine", ""};
	case Step::Kit:
		return {CueKind::Prompt, "Take the anchor kit from the table", ""};
	case Step::Anchors:
		return Variant == 0 ? Cue{CueKind::Prompt, "Pick two anchors you'd trust with a life. Check them first", ""}
			: Cue{CueKind::Prompt, "One is on. Never hang a life on one: find a second, on something else", ""};
	case Step::Load:
		return {CueKind::Prompt, "Lean on it before anyone's life is on it: hold E", "Lean on it before anyone's life is on it: hold X"};
	case Step::Edge:
		return {CueKind::Prompt, "Set the edge roller where the rope goes over", ""};
	case Step::Over:
		return Variant == 0 ? Cue{CueKind::Prompt, "At the master point: R to clip in, then go over the edge", "At the master point: hold X to clip in, then go over the edge"}
			: Cue{CueKind::Prompt, "Hold E to let rope through and walk back over the roller", "Squeeze LT to let rope through and walk back over the roller"};
	default:
		return {CueKind::Prompt, "", ""};   // Master has its own line (MasterLine); SayGo is hers
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	Clock += Dt;
	if (!bStarted && Clock >= T.StartDelay)
	{
		bStarted = true;
		if (Now == Step::Arrive)
		{
			Out.push_back({CueKind::Radio, "M12_Moss_01", ""});
		}
	}
	while (IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
	}

	// The help text: at once in a new step (or a new stage of it), then again when nothing has happened for a while.
	if (Now == Step::Arrive && !bStarted)
	{
		return Out;
	}
	const int Variant = Detail::HelpVariant(Now, In);
	if (Variant != HelpFor)
	{
		HelpFor = Variant;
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

std::string MasterLine(const MasterCheck& C, bool bPad)
{
	using Detail::Whole;
	switch (C.Why)
	{
	case Reason::None:
		return "Angle " + Whole(C.AngleDeg) + ": each leg takes " + Whole(C.Factor * 100.0) + " %   " + (bPad ? "[X]" : "[E]") + " Tie the master point";
	case Reason::TooWide:
		return "Too wide: " + Whole(C.AngleDeg) + ". Each leg would carry " + (C.Factor > 1.0 ? std::string("more than the load") : Whole(C.Factor * 100.0) + " % of the load")
			+ ". Step back towards the edge line";
	case Reason::TooFar:
		return "Further: the rope has to go over the edge there";
	case Reason::TooClose:
		return "Too close to the edge to work";
	case Reason::NotTowardsEdge:
		return "Out of line: the rope has to pull straight away from both anchors";
	case Reason::LegTooLong:
		return "The rope doesn't reach: " + Whole(C.LongestLeg) + " m to the far anchor";
	}
	return "";
}

const char* StepName(Step S)
{
	switch (S)
	{
	case Step::Arrive: return "find the officer in charge";
	case Step::Kit: return "take the anchor kit";
	case Step::Anchors: return "two anchors";
	case Step::Master: return "tie the master point";
	case Step::Load: return "lean on it";
	case Step::Edge: return "set the edge roller";
	case Step::SayGo: return "her word";
	case Step::Over: return "over the edge";
	case Step::Done: return "done";
	}
	return "?";
}
}  // namespace TD::Mission::Edge12
