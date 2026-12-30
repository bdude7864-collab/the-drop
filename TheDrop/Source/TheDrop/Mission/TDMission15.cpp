// THE DROP - mission 1.5 as plain logic. See TDMission15.h.
#include "TDMission15.h"

namespace TD::Mission::DeadAir
{
bool Mission::IsDone(const Input& In) const
{
	const bool bBoxGood = In.Boxes > 0 && In.BoxHears >= T.Lost && In.ShelfHears >= T.Clear;
	switch (Now)
	{
	case Step::Case: return In.bTold || In.BelowLip > 1.0;
	case Step::Over: return In.bOnRope && In.BelowLip >= 1.0;
	case Step::Listen: return bBoxGood || Silent > 1.0;
	case Step::Set: return bBoxGood;
	case Step::Below: return In.bOnShelf && In.Signal >= T.Clear && bFound;
	case Step::Lip: return In.bOnShelf && In.ToLip < T.NearLip;
	case Step::Light: return In.bDropped;
	case Step::Count: return Phase >= 8;
	case Step::Up: return In.bCalled;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	Now = Next;
	Clock = 0.0;
	HelpIn = 0.0;
	HelpFor = -1;
	switch (Next)
	{
	case Step::Below: Since = 0.0; break;
	case Step::Lip: Out.push_back({CueKind::Radio, "M15_Moss_Clear", "", 0.0}); break;
	case Step::Light: Out.push_back({CueKind::Radio, "M15_Moss_Light", "", 0.0}); break;
	case Step::Count:
		Since = 0.0;
		Out.push_back({CueKind::Radio, "M15_Moss_Count", "", 0.0});
		break;
	case Step::Done: Out.push_back({CueKind::Done, "", "", 0.0}); break;
	default: break;
	}
}

// What happens to him on the way, once each, whichever step he is at.
void Mission::OnTheWay(double Dt, const Input& In, std::vector<Cue>& Out)
{
	const bool bDeadAir = In.Signal < T.Lost && In.BelowLip > 15.0;
	Silent = bDeadAir ? Silent + Dt : 0.0;
	if (Now <= Step::Listen && Called < 3 && In.BelowLip >= T.Checks[Called])
	{
		static const char* Check[3] = {"M15_Moss_Check1", "M15_Moss_Check2", "M15_Moss_Check3"};
		Out.push_back({CueKind::Radio, Check[Called++], "", 0.0});
	}
	if (Now == Step::Set)
	{
		if (Silent >= T.AloneFor && Once(bAsked)) { Out.push_back({CueKind::Say, "M15_Eli_Moss", "", 0.0}); }
		if (bAsked && Silent >= T.AloneFor + T.Answer && Once(bAnswered)) { Out.push_back({CueKind::Clicks, "", "", 3.0}); }
		if (bAnswered && Silent >= T.AloneFor + T.Answer + 3.0 && Once(bWho)) { Out.push_back({CueKind::Say, "M15_Eli_Who", "", 0.0}); }
		if (In.Signal >= T.Clear && Clock > 1.0 && Once(bBack)) { Out.push_back({CueKind::Radio, "M15_Moss_Back", "", 0.0}); }
		if (In.Boxes > 0 && In.BoxHears >= T.Lost && In.ShelfHears < T.Clear && Once(bHidden)) { Out.push_back({CueKind::Radio, "M15_Moss_Hidden", "", 0.0}); }
		if (In.Boxes > 0 && In.BoxHears < T.Lost && Once(bDeaf)) { Out.push_back({CueKind::Say, "M15_Eli_Deaf", "", 0.0}); }
	}
	if (Now == Step::Below) { Since += Dt; }
	if (Now == Step::Below && !bFound)
	{
		if (!bAnswered && Since >= T.Finding) { bAnswered = true; Since = 0.0; Out.push_back({CueKind::Clicks, "", "", 3.0}); }
		else if (bAnswered && Since >= 2.4 && Once(bFound))
		{
			Since = 0.0;
			for (const char* Line : {"M15_Moss_Box", "M15_Eli_Key", "M15_Moss_Key"}) { Out.push_back({CueKind::Radio, Line, "", 0.0}); }
		}
	}
	if (Now == Step::Lip && Clock > 7.0 && !In.bRadio && Once(bEmpty)) { Out.push_back({CueKind::Radio, "M15_Eli_Empty", "", 0.0}); }
	if (Now == Step::Count) { CountDown(Dt, In, Out); }
}

void Mission::CountDown(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Since += Dt;
	const auto When = [&](bool bNow) { if (bNow) { ++Phase; Since = 0.0; } return bNow; };
	switch (Phase)
	{
	case 0: if (When(In.bLanded || Since >= T.LongestFall)) { Out.push_back({CueKind::LightLands, "", "", 0.0}); } break;
	case 1: if (When(Since >= 0.8)) { Out.push_back({CueKind::Radio, "M15_Eli_Down", "", 0.0}); Out.push_back({CueKind::Radio, "M15_Moss_Deep", "", 0.0}); } break;
	case 2: if (When(Since >= T.Lie && !In.bRadio)) { Out.push_back({CueKind::LightMoves, "", "", T.Move}); } break;      // not before Moss has said how deep that is
	case 3: if (When(Since >= 0.9)) { Out.push_back({CueKind::Radio, "M15_Eli_Moves", "", 0.0}); } break;
	case 4: if (When(Since >= T.Move - 0.9)) { Out.push_back({CueKind::LightOut, "", "", 0.0}); } break;
	case 5: if (When(Since >= 2.2 && !In.bRadio)) { Out.push_back({CueKind::Clicks, "", "", 3.0}); } break;
	case 6:
		if (When(Since >= 2.6))
		{
			for (const char* Line : {"M15_Moss_You", "M15_Eli_No", "M15_Ruiz_Up"}) { Out.push_back({CueKind::Radio, Line, "", 0.0}); }
		}
		break;
	case 7: When(Since >= 1.0 && !In.bRadio); break;
	default: break;
	}
}

int Mission::HelpVariant(const Input& In) const
{
	switch (Now)
	{
	case Step::Over: return In.bOnRope ? 1 : 0;
	case Step::Listen: return In.bDark ? 1 : In.BelowLip >= T.Ledge && In.BelowLip <= T.Ledge + 6.0 ? 2 : 0;
	case Step::Set:
		if (In.Boxes > 0) { return In.BoxHears < T.Lost ? 2 : 3; }
		return In.Signal < T.Lost ? 0 : 1;
	case Step::Below: return !In.bOnShelf ? (!bFound || Since < 0.6 || In.bRadio ? 4 : 0) : In.ShelfHears < T.Clear ? 1 : In.Signal < T.Clear ? 2 : 3;
	case Step::Lip: return !In.bOnRope ? 0 : In.bWeighted ? 2 : 1;
	default: return 0;
	}
}

Cue Mission::Help(Step Now, int Variant)
{
	const auto Say = [](const char* Text, const char* Pad = "") { return Cue{CueKind::Prompt, Text, Pad, 0.0}; };
	switch (Now)
	{
	case Step::Case: return Say("Moss is at the mast");
	case Step::Over: return Variant == 0 ? Say("Clip in at the master point: R", "Clip in at the master point: hold X")
		: Say("Hold E to let rope through, and walk back over the roller", "Squeeze LT to let rope through, and walk back over the roller");
	case Step::Listen: return Variant == 1 ? Say("Your lamp: L", "Your lamp: D-pad up") : Variant == 2 ? Say("The ledge beside you would do. Z sets the box down", "The ledge beside you would do. Hold D-pad down to set the box down") : Say("");
	case Step::Set:
		return Variant == 0 ? Say("Nothing gets through here. Back up to where you hear him") : Variant == 1 ? Say("Find the box a ledge. Z sets it down", "Find the box a ledge. Hold D-pad down to set it down")
			: Variant == 2 ? Say("The box hears nothing here. Take it up with you") : Say("The box hears the top, but the shelf is out of its sight. Take it lower");
	case Step::Below: return Variant == 0 ? Say("Down to the shelf") : Variant == 1 ? Say("The shelf hears nothing. The box wants another place") : Variant == 2 ? Say("Out from under the wall, to where the box can see you") : Say("");
	case Step::Lip: return Variant == 2 ? Say("Hold E until the rope hangs slack", "Squeeze LT until the rope hangs slack") : Variant == 1 ? Say("Off the rope: R", "Off the rope: hold X") : Say("Look where the bus went over");
	case Step::Light: return Say("Let a light fall: E", "Let a light fall: X");
	case Step::Up: return Say("Clip in and call it");
	default: return Say("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	Clock += Dt;
	OnTheWay(Dt, In, Out);
	while (IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
	}
	if (!bStarted)
	{
		if (Now == Step::Case && Clock < T.StartDelay) { return Out; }
		bStarted = true;
	}
	const int Variant = HelpVariant(In);
	if (Variant != HelpFor)
	{
		HelpFor = Variant;
		HelpIn = 0.0;
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !In.bBusy)
	{
		HelpIn = T.RemindEvery;
		const Cue C = Help(Now, Variant);
		if (!C.Text.empty()) { Out.push_back(C); }
	}
	return Out;
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Silent = 0.0;
	Called = Next > Step::Listen ? 3 : 0;
	bAsked = bAnswered = bWho = bBack = bDeaf = bHidden = Next > Step::Set;
	bFound = Next > Step::Below;
	bEmpty = Next > Step::Lip;
	Phase = Next > Step::Count ? 8 : 0;
	Since = 0.0;
	Enter(Next, Out);
	return Out;
}

const char* StepName(Step S)
{
	static const char* Names[] = {"case", "over", "listen", "set", "below", "lip", "light", "count", "up", "done"};
	return Names[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == StepName(static_cast<Step>(I))) { return static_cast<Step>(I); }
	}
	return Step::Done;
}
}  // namespace TD::Mission::DeadAir
