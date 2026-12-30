// THE DROP - mission 1.4 as plain logic. See TDMission14.h.
#include "TDMission14.h"

namespace TD::Mission::Bus41
{
bool Mission::IsDone(const Input& In) const
{
	switch (Now)
	{
	case Step::Word: return In.bGoSaid || In.BelowLip > 1.0;
	case Step::Over: return (In.bOnRope && In.BelowLip >= 1.0) || In.bOnShelf;
	case Step::Down: return In.bOnShelf;
	case Step::Shelf: return In.bPaneOut;
	case Step::Look: return In.Bands[Callum] != 0 && In.Bands[Joyce] != 0 && In.Bands[Gareth] != 0 && !In.bBleeds;
	case Step::Rig: return In.bRigged;
	case Step::Free: return In.bGarethIn;
	case Step::Haul1: return In.bGarethUp;
	case Step::Joyce: return In.bJoyceUp;
	case Step::Callum: return In.bCallumUp;
	case Step::Bell: return In.bBusGone;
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
	case Step::Shelf:
		Out.push_back({CueKind::Rocks, "wall", "", 0.0});
		Out.push_back({CueKind::Rocks, "shelf", "", 1.0});
		break;
	case Step::Rig:
		Out.push_back({CueKind::Gear, "", "", 0.0});
		Out.push_back({CueKind::Radio, "M14_Osei_Gear", "", 0.0});
		break;
	case Step::Bell:
		Out.push_back({CueKind::Rocks, "shelf", "", 0.0});
		Alone = 0.0;
		break;
	case Step::Up:
		Out.push_back({CueKind::Radio, "M14_Moss_Gone", "", 0.0});
		Out.push_back({CueKind::Radio, "M14_Eli_Here", "", 0.0});
		Out.push_back({CueKind::Radio, "M14_Ruiz_Count", "", 0.0});
		break;
	case Step::Done:
		Out.push_back({CueKind::Done, "", "", 0.0});
		break;
	default:
		break;
	}
}

// What happens to him on the way, once each, whichever step he is at.
void Mission::OnTheWay(double Dt, const Input& In, std::vector<Cue>& Out)
{
	if (!In.bOnShelf && Now <= Step::Down)
	{
		if (In.BelowLip >= 9.0 && Once(bLayers)) { Out.push_back({CueKind::Radio, "M14_Moss_Layers", "", 0.0}); }
		if (In.BelowLip >= T.RocksFrom && Once(bRocksOn)) { Out.push_back({CueKind::Rocks, "wall", "", 1.0}); }
		if (In.BelowLip >= 16.0 && Once(bBelow)) { Out.push_back({CueKind::Radio, "M14_Ruiz_Below", "", 0.0}); }
		if (Fell < 3 && In.BelowLip >= T.Falls[Fell])
		{
			++Fell;
			Out.push_back({CueKind::Fall, "wall", "", 0.0});
		}
		if (In.BelowLip >= 38.0 && Once(bLights)) { Out.push_back({CueKind::Radio, "M14_Moss_Lights", "", 0.0}); }
		if (In.BelowLip >= T.RocksTo && Once(bRocksOff)) { Out.push_back({CueKind::Rocks, "wall", "", 0.0}); }
	}
	if (Now == Step::Shelf && Clock > 1.5 && Once(bTail)) { Out.push_back({CueKind::Radio, "M14_Ruiz_Tail", "", 0.0}); }
	if (In.bOnShelf && In.ToBus < T.NearBus && !In.bBusGone && Once(bNear)) { Out.push_back({CueKind::Shift, "", "", 0.3}); }
	if (In.bPaneOut && Now <= Step::Look && Once(bHello)) { Out.push_back({CueKind::Talk, "M14_Callum_01", "", 0.0}); }
	if (In.bInBus && In.PastMiddle > 0.0 && Once(bMiddle))
	{
		Out.push_back({CueKind::Shift, "", "", 0.5});
		Out.push_back({CueKind::Radio, "M14_Ruiz_Weight", "", 0.0});
	}
	if (Now == Step::Rig && In.Bands[Gareth] != 1 && Clock > 8.0 && !In.bRadio && Once(bWrong)) { Out.push_back({CueKind::Radio, "M14_Ruiz_Order", "", 0.0}); }
	if (Now == Step::Free && In.bInBus && In.PastMiddle > 1.5 && !In.bSeatFree && Once(bLever)) { Out.push_back({CueKind::Talk, "M14_Gareth_02", "", 0.0}); }
	if (In.bSeatFree && Once(bSeat)) { Out.push_back({CueKind::Shift, "", "", 0.8}); }
	if (Now == Step::Haul1)
	{
		if (In.Moved >= T.ShiftAt && Once(bHaulShift)) { Out.push_back({CueKind::Shift, "", "", 0.6}); }
		if (In.Moved >= T.FallAt && Once(bHaulFall))
		{
			Out.push_back({CueKind::Fall, "shelf", "", 0.0});
			Out.push_back({CueKind::Radio, "M14_Osei_Below", "", 0.0});
		}
	}
	if (In.bGarethUp && Now <= Step::Joyce && Once(bOneUp)) { Out.push_back({CueKind::Radio, "M14_Ruiz_OneUp", "", 0.0}); }
	if (Now == Step::Bell)
	{
		Alone = In.bInBus || In.ToBus < 1.2 ? 0.0 : Alone + Dt;
		if (!bRang && Alone >= T.Quiet && !In.bRadio) { bRang = true; Alone = 0.0; Out.push_back({CueKind::Bell, "", "", 0.0}); }
		else if (bRang && !bSpoke && Alone >= T.AfterBell) { bSpoke = true; Alone = 0.0; Out.push_back({CueKind::Radio, "M14_Eli_Bell", "", 0.0}); }
		else if (bSpoke && !bWent && Alone >= T.AfterWords) { bWent = true; Out.push_back({CueKind::Go, "", "", 0.0}); }
	}
}

int Mission::HelpVariant(Step Now, const Input& In)
{
	switch (Now)
	{
	case Step::Over: return In.bOnRope ? 1 : 0;
	case Step::Down: return In.bDark ? 1 : 0;
	case Step::Shelf: return !In.bOnRope ? 1 : In.bWeighted ? 2 : 0;
	case Step::Look: return !In.bInBus ? 0 : 1;
	case Step::Free: return !In.bSeatFree ? 0 : !In.bStretcherIn ? 1 : 2;
	case Step::Haul1: return In.bArrived ? 1 : 0;
	case Step::Joyce: return !In.bJoyceTalked ? 0 : In.bJoyceIn ? (In.bArrived ? 4 : 3) : In.bStretcherIn ? 2 : 1;
	case Step::Bell: return In.bInBus ? 1 : 0;
	default: return 0;
	}
}

Cue Mission::Help(Step Now, int Variant)
{
	const auto Say = [](const char* Text, const char* Pad = "") { return Cue{CueKind::Prompt, Text, Pad, 0.0}; };
	switch (Now)
	{
	case Step::Word: return Say("Watch Manager Ruiz is at the edge");
	case Step::Over: return Variant == 0 ? Say("Clip in at the master point: R", "Clip in at the master point: hold X")
		: Say("Hold E to let rope through, and walk back over the roller", "Squeeze LT to let rope through, and walk back over the roller");
	case Step::Down: return Variant == 1 ? Say("Your lamp: L", "Your lamp: D-pad up") : Say("");
	case Step::Shelf: return Variant == 2 ? Say("Hold E until the rope hangs slack", "Squeeze LT until the rope hangs slack") : Variant == 0 ? Say("Off the rope: R. Walk soft", "Off the rope: hold X. Walk soft") : Say("The back window. Hold E to knock it out", "The back window. Hold X to knock it out");
	case Step::Look: return Variant == 0 ? Say("In at the back window") : Say("Talk to them, look them over, put a band on each");
	case Step::Rig: return Say("The gear is at the wall. Rig the haul: pulley, clamp, line");
	case Step::Free: return Variant == 0 ? Say("Gareth's leg is under the dash. The lever is under his seat") : Variant == 1 ? Say("Bring the stretcher in from the wall") : Say("Strap him in");
	case Step::Haul1: return Variant == 0 ? Say("Out to the wall, and pull") : Say("Hook him to the crew's rope");
	case Step::Joyce:
		return Variant == 0 ? Say("Joyce is next") : Variant == 1 ? Say("Bring the stretcher in from the wall") : Variant == 2 ? Say("Strap her in") : Variant == 3 ? Say("Out to the wall, and pull") : Say("Hook her to the crew's rope");
	case Step::Callum: return Say("Callum can climb. Tell him it is time");
	case Step::Bell: return Variant == 1 ? Say("Everybody is out. Get off the bus") : Say("");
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
		if (Now == Step::Word && Clock < T.StartDelay)
		{
			return Out;
		}
		bStarted = true;
	}
	const int Variant = HelpVariant(Now, In);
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
		if (!C.Text.empty())
		{
			Out.push_back(C);
		}
	}
	return Out;
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	bLayers = bRocksOn = bBelow = bLights = bRocksOff = Next > Step::Over;
	Fell = Next > Step::Over ? 3 : 0;
	bTail = bNear = Next > Step::Shelf;
	bHello = Next >= Step::Look;
	bMiddle = bWrong = Next > Step::Rig;
	bLever = bSeat = Next > Step::Free;
	bHaulShift = bHaulFall = bOneUp = Next > Step::Haul1;
	bRang = bSpoke = bWent = Next > Step::Bell;
	Enter(Next, Out);
	return Out;
}

const char* StepName(Step S)
{
	static const char* Names[] = {"word", "over", "down", "shelf", "look", "rig", "free", "haul1", "joyce", "callum", "bell", "up", "done"};
	return Names[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == StepName(static_cast<Step>(I)))
		{
			return static_cast<Step>(I);
		}
	}
	return Step::Done;
}
}  // namespace TD::Mission::Bus41
