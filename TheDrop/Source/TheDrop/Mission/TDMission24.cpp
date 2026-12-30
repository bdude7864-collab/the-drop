// THE DROP - mission 2.4 "Old Low Bank", see the header.
#include "TDMission24.h"

#include <algorithm>

namespace TD::Mission::LowBank
{
namespace
{
using Evidence::Item;
using Relief::Why;

const char* const Names24[] = {"air", "down", "yard", "papers", "chapel", "camp", "done"};
enum Once24 { Mouth, Steps, Swollen, Desk, GlareSaid, DarkSaid, MovedSaid, Page2, Page3, Blank, LampOff, Lower, Pressed, Plan, Board, Right, Wrong, Mine, Disused, Inside, Hand, Read, Camp, Asked, Timber };

Cue Say24(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names24[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names24[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

bool Mission::Once(int Which)
{
	const unsigned long long Bit = 1ull << Which;
	if ((Told & Bit) != 0ull) { return false; }
	Told |= Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More)
{
	for (const Beat& B : More)
	{
		if (B.Kind != CueKind::Radio || Have.bRelay) { Beats.push_back(B); }
	}
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	switch (Next)
	{
	case Step::Air: Tell({{2.5, K::Say, "M24_Priya_Filled", Step::Air}, {1.2, K::Say, "M24_Eli_Air", Step::Air}, {0.5, K::Say, "M24_Priya_Where", Step::Air}}); break;
	case Step::Down: Tell({{0.6, K::Say, "M24_Priya_Ginnel", Step::Down}, {1.4, K::Say, "M24_Eli_Timber", Step::Down}}); break;
	case Step::Yard:
		Tell({{1.2, K::Say, "M24_Priya_Yard", Step::Yard}, {0.8, K::Say, "M24_Eli_Pit", Step::Papers}, {2.2, K::Radio, "M24_Joyce_Print", Step::Papers}});
		if (Have.bRelay) { Tell({{1.0, K::Say, "M24_Priya_Print", Step::Papers}}); }
		break;
	case Step::Chapel: Tell({{1.0, K::Say, "M24_Eli_Left", Step::Chapel}}); break;
	case Step::Camp: Tell({{2.0, K::Say, "M24_Eli_Camp", Step::Camp}, {0.6, K::Say, "M24_Priya_Camp", Step::Camp}, {0.6, K::Say, "M24_Eli_Roof", Step::Camp}}); break;
	case Step::Done: { Cue C; C.Kind = K::Done; Out.push_back(C); break; }
	default: break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	KnockIn = -1.0;
	Knocked = Flats = 0;
	bCounted = Next > Step::Papers;
	bAsked = false;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Air: return In.Off >= Boards;
	case Step::Down: return In.bInYard;
	case Step::Yard: return (bSilent && Clock > 1.0) || In.Where != Room::Outside;
	case Step::Papers: return Has(In, Item::Last) && Has(In, Item::Pressed) && bCounted && Has(In, Item::Tallies) && bSilent;
	case Step::Chapel: return Has(In, Item::Names) && bSilent;
	case Step::Camp: return Knocked >= Knocks && bSilent && Clock >= T.Look;
	case Step::Done: return false;
	}
	return false;
}

// How the last picture came out, and what is on it.
void Mission::Pictures(const Input& In)
{
	using K = CueKind;
	if (In.Shots == ShotsWas) { return; }
	ShotsWas = In.Shots;
	if (In.Last != Why::Fine)
	{
		if (In.Last == Why::Glare && Once(GlareSaid)) { Tell({{0.5, K::Say, "M24_Priya_Glare", Now}}); }
		else if (In.Last == Why::Dark && Once(DarkSaid)) { Tell({{0.5, K::Say, "M24_Priya_Dark", Now}}); }
		else if (In.Last == Why::Shaken && Once(MovedSaid)) { Tell({{0.5, K::Say, "M24_Priya_Moved", Now}}); }
		else if (In.Last == Why::Flat)
		{
			// what is wrong with the light he finds out himself; the third time she tells him
			++Flats;
			if (Once(Blank)) { Tell({{0.5, K::Say, "M24_Priya_Blank", Now}}); }
			else if (In.bHeadLamp && Once(LampOff)) { Tell({{0.5, K::Say, "M24_Priya_LampOff", Now}}); }
			else if (!In.bHeadLamp && Once(Lower)) { Tell({{0.5, K::Say, "M24_Priya_Lower", Now}}); }
		}
		return;
	}
	switch (In.Of)
	{
	case Item::Pages:
		if (Once(Page2)) { Tell({{0.8, K::Say, "M24_Priya_Page2", Step::Papers}, {0.9, K::Say, "M24_Eli_Four", Step::Papers}}); }
		break;
	case Item::Last:
		if (Once(Page3)) { Tell({{0.8, K::Say, "M24_Priya_Page3", Step::Papers}, {0.9, K::Say, "M24_Eli_Cut", Step::Papers}, {1.2, K::Say, "M24_Priya_Leaned", Step::Papers}}); }
		break;
	case Item::Pressed:
		if (Once(Pressed))
		{
			Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [](const Beat& B) { return B.Text == "M24_Priya_Leaned"; }), Beats.end());
			Tell({{1.0, K::Say, "M24_Priya_Read1", Step::Papers}, {0.9, K::Say, "M24_Priya_Read2", Step::Papers}, {1.4, K::Say, "M24_Eli_Knew", Step::Papers}, {0.6, K::Say, Have.bRelay ? "M24_Priya_Knew" : "M24_Priya_Ninth", Step::Papers}});
		}
		break;
	case Item::Plan:
		if (Once(Plan)) { Tell({{0.8, K::Say, "M24_Priya_Plan", Step::Papers}, {0.8, K::Say, "M24_Eli_Plan", Step::Papers}}); }
		break;
	case Item::Tallies: break;
	case Item::Names:
		if (Once(Read))
		{
			Tell({{1.0, K::Say, "M24_Priya_Webb", Step::Camp}, {0.8, K::Say, "M24_Eli_Webb", Step::Camp}, {1.2, K::Say, "M24_Priya_Pells", Step::Camp}, {0.8, K::Say, "M24_Eli_Many", Step::Camp},
				{0.7, K::Say, "M24_Priya_Nineteen", Step::Camp}, {2.0, K::Say, "M24_Priya_Candles", Step::Camp}});
		}
		break;
	}
}

// He has stopped chalking and says: that is all of them.
void Mission::Counted(const Input& In)
{
	using K = CueKind;
	if (In.Counts == CountsWas || bCounted) { CountsWas = In.Counts; return; }
	CountsWas = In.Counts;
	if (In.Strokes == Empty)
	{
		bCounted = true;
		if (Once(Right)) { Tell({{0.8, K::Say, "M24_Priya_Right", Step::Papers}, {1.0, K::Say, "M24_Eli_Disused", Step::Papers}}); }
	}
	else if (Once(Wrong)) { Tell({{0.8, K::Say, "M24_Priya_Wrong", Step::Papers}}); }
	else
	{
		bCounted = true;         // nobody is held up by a number for ever
		if (Once(Mine)) { Tell({{0.8, K::Say, "M24_Priya_Mine", Step::Papers}, {1.0, K::Say, "M24_Eli_Disused", Step::Papers}}); }
	}
}

// What happens within a step and has a line of its own.
void Mission::Listen(const Input& In)
{
	using K = CueKind;
	if (Now == Step::Air && In.Along > 19.0 && Once(Mouth)) { Tell({{0.3, K::Say, "M24_Eli_Ginnel", Step::Air}}); }
	if (Now == Step::Down && In.bOnSteps && Once(Steps)) { Tell({{1.0, K::Say, "M24_Priya_Steps", Step::Down}}); }
	if ((Now == Step::Yard || Now == Step::Papers) && In.bDoor && Once(Swollen)) { Tell({{0.6, K::Say, "M24_Eli_Door", Step::Papers}}); }
	if (Now == Step::Papers)
	{
		if (In.Where == Room::Office && Once(Desk)) { Tell({{1.0, K::Say, Have.bCamera ? "M24_Priya_Touch" : "M24_Priya_NoCamera", Step::Papers}}); }
		if (In.Where == Room::Lamps && Once(Board)) { Tell({{1.0, K::Say, "M24_Priya_Tally", Step::Papers}, {0.8, K::Say, "M24_Eli_Empty", Step::Papers}, {0.6, K::Say, "M24_Priya_Count", Step::Papers}}); }
	}
	if (Now == Step::Chapel && In.Where == Room::Chapel)
	{
		if (Once(Inside)) { Tell({{1.6, K::Say, "M24_Eli_Chapel", Step::Chapel}, {0.8, K::Say, "M24_Priya_Chapel", Step::Chapel}, {2.4, K::Say, "M24_Priya_Rail", Step::Chapel}}); }
	}
	Pictures(In);
	Counted(In);
	if (Now == Step::Camp && In.Parts >= CampParts && !bAsked && Beats.empty() && !In.bSpoken)
	{
		bAsked = true;
		if (Once(Asked)) { Tell({{1.6, K::Say, "M24_Priya_Harmonium", Step::Camp}}); }
	}
}

// Three notes, a key that says nothing, a long silence, and then something counts to three.
void Mission::Knocking(double Dt, const Input& In, std::vector<Cue>& Out)
{
	if (Now != Step::Camp || In.Keys < Notes || Knocked >= Knocks) { return; }
	if (KnockIn < 0.0) { KnockIn = T.Silence; }
	KnockIn -= Dt;
	if (KnockIn > 0.0) { return; }
	++Knocked;
	KnockIn = T.Between;
	Clock = 0.0;
	Cue C;
	C.Kind = CueKind::Knock;
	C.Number = Knocked;
	Out.push_back(C);
	if (Knocked == Knocks && Once(Timber))
	{
		Beats.clear();
		Tell({{1.8, CueKind::Say, "M24_Priya_Timber", Step::Camp}, {1.2, CueKind::Say, "M24_Eli_Three", Step::Camp}});
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	// nobody talks over the harmonium
	if (Now == Step::Camp && In.Keys > 0 && Knocked < Knocks) { return; }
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
	case Step::Air: return Say24(In.Along > 19.0 ? "Put the bar behind the boards" : "Find out where the air goes");
	case Step::Down: return Say24("Down the steps. Crouch where the timber has come down");
	case Step::Yard: return Say24("");
	case Step::Papers:
	{
		if (In.Where == Room::Lamps && !bCounted) { return Say24(In.Strokes == 0 ? "Chalk a stroke for every empty hook" : "Put the chalk down when you have them all"); }
		if (In.Where == Room::Lamps && !Has(In, Item::Tallies)) { return Say24(Have.bCamera ? "Photograph the board" : "Hold the light still while she writes"); }
		const bool bLamps = bCounted && Has(In, Item::Tallies);
		if (In.Where == Room::Office)
		{
			if (!Has(In, Item::Pages)) { return Say24(Have.bCamera ? "Photograph the report. Hold still" : "Hold the light still while she writes"); }
			if (!In.bTurned) { return Say24("Turn the page"); }
			if (!Has(In, Item::Last)) { return Say24(Have.bCamera ? "Photograph the last page" : "Hold the light still while she writes"); }
			if (!Has(In, Item::Pressed)) { return Say24(Flats >= 3 ? "Head lamp off, lantern down beside the desk pad" : "Look at the pad that lay under it"); }
			return bLamps ? Say24("") : Say24("There is a lamp room across the yard");
		}
		if (!In.bDoor) { return Say24("Look at the pit office and the lamp room"); }
		if (!Has(In, Item::Pressed)) { return Say24("There is more on that desk"); }
		return bLamps ? Say24("") : Say24("There is a lamp room across the yard");
	}
	case Step::Chapel:
		if (In.Where != Room::Chapel) { return Say24("Go into the chapel"); }
		return Has(In, Item::Names) ? Say24("") : Say24(Flats >= 2 ? "Light from the side, and none from the front" : "Look at the rail");
	case Step::Camp:
		if (In.Parts < CampParts) { return Say24("Set up the camp"); }
		return bAsked && In.Keys < Notes ? Say24("Try the harmonium") : Say24("");
	default: return Say24("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Air, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In);
	Knocking(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(In);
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
}  // namespace TD::Mission::LowBank
