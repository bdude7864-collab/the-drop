// THE DROP - mission 2.2 "The Street Below", the logic. See TDMission22.h.
#include "TDMission22.h"

#include <algorithm>

namespace TD::Mission::Below
{
namespace
{
const char* const Names22[] = {"hang", "street", "survey", "place", "camp", "lights", "done"};

Cue Say22(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Act22(CueKind Kind, double Number = 0.0)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}
}  // namespace

const char* StepName(Step S)
{
	return Names22[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names22[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

bool Mission::Needs(Part P) const
{
	switch (P)
	{
	case Part::Tarpaulin: return Have.bTarpaulin;
	case Part::Stove: return Have.bStove;
	case Part::Bags: return Have.bBags;
	case Part::Relay: return Have.bRelay;
	}
	return false;
}

bool Mission::IsSetUp(const Input& In) const
{
	for (int I = 0; I < Parts; ++I)
	{
		if (Needs(static_cast<Part>(I)) && !In.bSetUp[I]) { return false; }
	}
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More)
{
	for (const Beat& B : More)
	{
		// what would come over the radio does not come without the relay
		if (B.Kind != CueKind::Radio || Have.bRelay || Now == Step::Hang) { Beats.push_back(B); }
	}
}

std::vector<Mission::Beat> Mission::Opening(Step S) const
{
	using K = CueKind;
	switch (S)
	{
	case Step::Hang:
		return {{4.0, K::Radio, "M22_Moss_Down", Step::Hang}, {3.0, K::Say, "M22_Priya_Quiet", Step::Hang}, {0.9, K::Say, "M22_Eli_No", Step::Hang}};
	case Step::Survey:
		return {{0.6, K::Say, "M22_Priya_Staff", Step::Survey}};
	case Step::Place:
		return {{1.0, K::Say, "M22_Priya_Place", Step::Place}, {0.6, K::Say, "M22_Eli_Place", Step::Place}};
	case Step::Camp:
	{
		std::vector<Beat> Out = {{0.6, K::Say, "M22_Eli_Here", Step::Camp}, {1.2, K::Say, "M22_Priya_Camp", Step::Camp}};
		if (!Have.bTarpaulin) { Out.push_back({1.5, K::Say, "M22_Eli_NoTarp", Step::Camp}); }
		if (!Have.bStove) { Out.push_back({2.0, K::Say, "M22_Priya_Cold", Step::Camp}); }
		if (!Have.bRelay) { Out.push_back({2.0, K::Say, "M22_Eli_NoRadio", Step::Camp}); }
		return Out;
	}
	default:
		return {};
	}
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const std::vector<Beat> More = Opening(Next);
	Beats.insert(Beats.end(), More.begin(), More.end());
	if (Next == Step::Lights)
	{
		Out.push_back(Act22(CueKind::WhiteLights));
		Tell({{1.6, CueKind::Say, "M22_Priya_Lights", Step::Lights}});
	}
	if (Next == Step::Done) { Out.push_back(Act22(CueKind::Done, Have.bBags ? 1.0 : 0.0)); }
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	for (bool& One : bRead) { One = Next > Step::Survey; }
	Taking = BagWas = -1;
	Held = LampIn = SeenFor = 0.0;
	bHeard = bCounted = false;
	Moved = 0;
	Bag.PickUp();
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Hang: return In.bDown;
	case Step::Street: return In.bHerDown && Clock >= T.Hush && bSilent;
	case Step::Survey: return Readings() == Stations && bSilent;
	case Step::Place: return In.Site != nullptr && Camp::WillDo(*In.Site) && Bag.IsDown() && Bag.GetFor() >= T.Settle && bSilent;
	case Step::Camp: return IsSetUp(In) && Clock >= T.Evening && bSilent;
	case Step::Lights: return bCounted && bSilent;
	case Step::Done: return false;
	}
	return false;
}

// He holds the staff, she reads it, and for that it has to be dark.
void Mission::Measure(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	LampIn -= Dt;
	const bool bHolds = In.Holds >= 0 && In.Holds < Stations && !bRead[In.Holds];
	if (!bHolds)
	{
		// whoever lets go too early loses the number bit by bit; coming back at once is no harm
		if (Held > 3.0 && Taking >= 0 && Held < T.Reading && Beats.empty() && LampIn <= 0.0)
		{
			LampIn = T.LampSaid;
			Tell({{0.2, K::Say, "M22_Priya_Moved", Step::Survey}});
		}
		Held = (std::max)(0.0, Held - T.Slip * Dt);
		return;
	}
	if (In.Holds != Taking)
	{
		Taking = In.Holds;
		Held = 0.0;
		bHeard = false;
	}
	if (In.bLamp)
	{
		if (LampIn <= 0.0)
		{
			LampIn = T.LampSaid;
			Tell({{0.3, K::Say, "M22_Priya_Lamp", Step::Survey}});
		}
		return;
	}
	Held += Dt;
	if (!bHeard && Readings() > 0 && Held >= 0.55 * T.Reading)
	{
		bHeard = true;
		Out.push_back(Act22(K::Heard, Readings()));
	}
	if (Held < T.Reading) { return; }
	const int Before = Readings();
	bRead[Taking] = true;
	Held = 0.0;
	Out.push_back(Act22(K::Reading, Taking));
	switch (static_cast<Station>(Taking))
	{
	case Station::Lamp: Tell({{0.8, K::Say, "M22_Priya_Read1", Step::Survey}}); break;
	case Station::Doorstep: Tell({{0.8, K::Say, "M22_Priya_Read2", Step::Survey}}); break;
	case Station::Crack:
		if (Have.bGasMeter) { Tell({{0.8, K::Say, "M22_Priya_Gas", Step::Survey}}); }
		else { Tell({{0.8, K::Say, "M22_Eli_Smell", Step::Survey}, {0.6, K::Say, "M22_Priya_Smell", Step::Survey}}); }
		break;
	}
	// the first sound in the dark they talk about, the second they do not
	if (Before == 1) { Tell({{1.0, K::Say, "M22_Priya_Drip", Step::Survey}, {0.7, K::Say, "M22_Eli_Drip", Step::Survey}}); }
	if (Before == 2) { Tell({{2.5, K::Say, "M22_Priya_Light", Step::Survey}}); }
}

// The bag stands somewhere: does the place put up with it?
void Mission::Settle(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	if (In.BagAt != BagWas)
	{
		if (BagWas >= 0 && Bag.GetWorst() != Camp::Fault::None) { ++Moved; }
		BagWas = In.BagAt;
		if (In.BagAt >= 0 && In.Site != nullptr) { Bag.PutDown(*In.Site); }
		else { Bag.PickUp(); }
	}
	const int Sign = Bag.Tick(Dt);
	if (Sign == 0) { return; }
	Out.push_back(Act22(K::Sign, Sign));
	if (Sign == 2)
	{
		Tell({{0.6, K::Say, "M22_Eli_Not", Step::Place}});
		return;
	}
	switch (Bag.GetWorst())
	{
	case Camp::Fault::Overhead: Tell({{0.8, K::Say, "M22_Priya_Grit", Step::Place}}); break;
	case Camp::Fault::Water: Tell({{0.8, K::Say, "M22_Priya_Wet", Step::Place}}); break;
	case Camp::Fault::Trap: Tell({{0.8, K::Say, "M22_Priya_Way", Step::Place}}); break;
	default: Tell({{0.8, K::Say, "M22_Priya_Wind", Step::Place}}); break;
	}
}

// What happens within a step and has a line of its own.
void Mission::Listen(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	if (In.Found > FoundTold && Now >= Step::Street && Now <= Step::Camp)
	{
		if (FoundTold == 0) { Tell({{0.8, K::Say, "M22_Eli_Found", Step::Camp}, {0.6, K::Say, "M22_Priya_Found", Step::Camp}}); }
		FoundTold = In.Found;
	}
	if (Now == Step::Street && In.bHerDown && Clock >= T.Hush && Clock - Dt < T.Hush)
	{
		Tell({{0.0, K::Say, "M22_Priya_Milk", Step::Street}, {1.0, K::Say, "M22_Eli_Milk", Step::Street}, {2.0, K::Say, "M22_Priya_Lift", Step::Survey}});
	}
	if (Now == Step::Survey) { Measure(Dt, In, Out); }
	if (Now == Step::Place) { Settle(Dt, In, Out); }
	if (Now == Step::Camp)
	{
		// each part has its line when it stands, and the pictures go up with the first word over the relay
		static const char* const Stands[Parts] = {"", "M22_Priya_Tea", "", ""};
		for (int I = 0; I < Parts; ++I)
		{
			const bool bNew = In.bSetUp[I] && !bStands[I] && Needs(static_cast<Part>(I));
			bStands[I] = bStands[I] || In.bSetUp[I];
			if (bNew && Stands[I][0] != '\0') { Tell({{1.5, K::Say, Stands[I], Step::Camp}}); }
			if (bNew && static_cast<Part>(I) == Part::Relay)
			{
				Tell({{1.2, K::Radio, Have.bMoss ? "M22_Joyce_Hear" : "M22_Moss_Hear", Step::Camp}});
				if (Have.bCamera) { Tell({{2.0, K::Radio, "M22_Joyce_Pictures", Step::Camp}}); }
			}
		}
	}
	if (Now == Step::Lights && !bCounted)
	{
		SeenFor = In.bSeen ? SeenFor + Dt : SeenFor;
		if (SeenFor > 0.0 && SeenFor - Dt <= 0.0) { Out.push_back(Act22(K::Shade)); }
		if (SeenFor >= T.Count)
		{
			bCounted = true;
			Tell({{0.0, K::Say, "M22_Eli_Count", Step::Lights}});
			if (Have.bRelay) { Tell({{0.9, K::Say, "M22_Priya_Who", Step::Lights}, {3.0, K::Radio, Have.bMoss ? "M22_Joyce_Nobody" : "M22_Moss_Nobody", Step::Lights}}); }
			else { Tell({{1.2, K::Say, "M22_Eli_NotOurs", Step::Lights}}); }
		}
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	if (Beats.empty() || Quiet < Beats.front().Wait || In.bSpoken) { return; }
	Cue C;
	C.Kind = Beats.front().Kind;
	C.Text = Beats.front().Text;
	Out.push_back(C);
	Beats.erase(Beats.begin());
	Quiet = 0.0;
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Hang: return In.bFeet ? Say22("Unclip with X", "Hold X to unclip") : Say22("Down to the street");
	case Step::Survey:
		if (In.Holds >= 0) { return In.bLamp ? Say22("Lamp off", "Lamp off") : Say22(""); }
		return Say22(Readings() == 0 ? "Hold the staff for her: the lamp post, the doorstep, the crack" : "Hold the staff at the next place");
	case Step::Place:
		if (Bag.HasSaidAll()) { return Say22("Pick the bag up again: not here"); }
		return In.BagAt < 0 ? Say22("Find a place for the night. Look up, at the floor, and back") : Say22("");
	case Step::Camp: return IsSetUp(In) ? Say22("") : Say22("Set up the camp");
	case Step::Lights: return In.bSeen ? Say22("") : Say22("Look down the street");
	default: return Say22("");      // on the street there is nothing to be done but to look
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Hang, Out);
	}
	// on the street the clock waits for her, and in the camp for the last thing to stand
	const bool bWaits = (Now == Step::Street && !In.bHerDown) || (Now == Step::Camp && !IsSetUp(In));
	Clock += bWaits ? 0.0 : Dt;
	Speak(Dt, In, Out);
	Listen(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(0.0, In, Out);
	}
	if (Now == Step::Done || In.bBusy || !Beats.empty() || In.bSpoken) { return Out; }
	const Cue C = Help(In);
	if (C.Text != HelpFor)
	{
		HelpFor = C.Text;
		HelpIn = (std::min)(HelpIn, T.StartDelay);
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !C.Text.empty())
	{
		HelpIn = T.RemindEvery;
		Out.push_back(C);
	}
	return Out;
}
}  // namespace TD::Mission::Below
