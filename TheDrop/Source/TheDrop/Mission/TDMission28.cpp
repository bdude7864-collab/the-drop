// THE DROP - mission 2.8 "Lena's Notes", see the header.
#include "TDMission28.h"

#include <algorithm>

namespace TD::Mission::Notes
{
namespace
{
const char* const Names28[] = {"follow", "wall", "crack", "pages", "line", "falls", "cut", "hide", "rim", "closed", "done"};
enum Once28
{
	Morning28, Noise28, Bolts28, Slip28, Both28, Middle28, Fell28, Last28, Yellow28, Book28, Page28, Table28, Third28, Glare28, Shot28, All28, Hang28, Pull28, Away28, Down28, End28, Dead28, Leaves28, Voices28,
	Hidden28, Number28, Talk28, Gate28, Dark28, Label28, Plan28, Struck28
};

Cue Help28(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only28(CueKind Kind, int Number = 0)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names28[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names28[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

bool Mission::Once(int Bit)
{
	if (Has(Bit)) { return false; }
	Told |= 1ull << Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }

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
	case Step::Follow: Tell({{2.0, K::Say, "M28_Eli_Slept", Step::Follow}, {1.0, K::Say, "M28_Priya_Counted", Step::Follow}}); break;
	case Step::Wall: Tell({{0.8, K::Say, "M28_Eli_Slings", Step::Wall}, {0.8, K::Say, "M28_Priya_Both", Step::Wall}, {0.7, K::Say, "M28_Eli_Quicker", Step::Wall}}); break;
	case Step::Crack: break;
	case Step::Pages: Tell({{0.8, K::Say, "M28_Priya_You", Step::Pages}}); break;
	case Step::Line: Tell({{2.2, K::Say, "M28_Eli_Street", Step::Line}, {1.4, K::Say, "M28_Priya_Milk", Step::Line}, {2.0, K::Say, "M28_Eli_Line", Step::Line}, {1.0, K::Say, "M28_Priya_Box", Step::Line}}); break;
	case Step::Falls: Tell({{2.6, K::Say, "M28_Eli_Winding", Step::Falls}, {1.4, K::Radio, "M28_Moss_Broken", Step::Falls}, {0.5, K::Say, "M28_Eli_Again", Step::Falls}, {0.3, K::Radio, "M28_Moss_Away", Step::Falls}, {0.0, K::CutsIt, "", Step::Falls}, {0.9, K::Shout, "M28_Eli_Run", Step::Falls}}); break;
	case Step::Cut: Tell({{2.8, K::Say, "M28_Priya_Here", Step::Cut}, {0.9, K::Say, "M28_Eli_Stay", Step::Cut}}); break;
	case Step::Hide: break;
	case Step::Rim: break;
	case Step::Closed: Tell({{1.4, K::Say, "M28_Moss_Ten", Step::Closed}, {1.2, K::Say, "M28_Moss_Kettle", Step::Closed}}); break;
	case Step::Done: Out.push_back(Only28(K::Done)); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	Slips = Blinds = Lamps = Falls = 0;
	LampIn = 0.0;
	Enter(Next, Out);
	return Out;
}

void Mission::Again()
{
	std::vector<Cue> Nothing;
	Enter(Step::Line, Nothing);
	Beats.clear();
	Told |= 1ull << Hang28;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Follow: return In.bOnWall;
	case Step::Wall: return In.bAcross;
	case Step::Crack: return In.bBook;
	case Step::Pages: return Has(Leaves28) && In.Place >= 2;
	case Step::Line: return In.bHung && In.Pulls >= 3;
	case Step::Falls: return In.bLanded && !In.bStruck;
	case Step::Cut: return Has(Dead28) && bSilent && In.Place >= 3;
	case Step::Hide: return In.bUp;
	case Step::Rim: return In.bTalkOver;
	case Step::Closed: return Has(Plan28) && bSilent && Quiet > T.Look;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	switch (Now)
	{
	case Step::Follow:
		if (In.bStaff && Once(Morning28)) { Tell({{0.6, K::Say, "M28_Eli_Read", Step::Follow}, {0.8, K::Say, "M28_Priya_Day", Step::Follow}}); }
		if (In.bAtWall && Once(Noise28)) { Tell({{0.8, K::Say, "M28_Eli_Noise", Step::Follow}, {0.9, K::Say, "M28_Priya_Pool", Step::Follow}, {1.6, K::Say, "M28_Eli_Bolts", Step::Follow}, {0.8, K::Say, "M28_Priya_Rope", Step::Follow}}); }
		break;
	case Step::Wall:
		if (In.Held > Slips)
		{
			Slips = In.Held;
			if (Once(Slip28)) { Tell({{0.3, K::Shout, "M28_Priya_Slip", Step::Wall}, {0.7, K::Say, "M28_Eli_Held", Step::Wall}}); }
		}
		if (In.bBothOff && Once(Both28)) { Tell({{1.2, K::Whisper, "M28_Eli_Both", Step::Wall}}); }
		if (In.Along > 0.5 && Once(Middle28)) { Tell({{0.6, K::Say, "M28_Eli_Down", Step::Wall}}); }
		if (In.bFell && Once(Fell28))
		{
			Beats.clear();
			++Falls;
			Tell({{2.8, K::Say, "M28_Priya_Hand", Step::Wall}, {1.4, K::Say, "M28_Eli_Off", Step::Wall}, {0.8, K::Say, "M28_Priya_Saw", Step::Wall}});
		}
		break;
	case Step::Crack:
		if (In.bLast && Once(Last28)) { Tell({{1.0, K::Say, "M28_Eli_Last", Step::Crack}, {1.2, K::Say, "M28_Priya_Beside", Step::Crack}}); }
		if (In.bSeenYellow && Once(Yellow28)) { Tell({{0.5, K::Say, "M28_Eli_Yellow", Step::Crack}, {0.8, K::Say, "M28_Priya_Arm", Step::Crack}}); }
		break;
	case Step::Pages:
		if (In.bBook && Once(Book28)) { Tell({{0.2, K::Say, "M28_Eli_Bag", Step::Pages}}); }
		if (In.Page >= 1 && Once(Page28)) { Tell({{0.8, K::Say, "M28_Eli_Cover", Step::Pages}, {1.8, K::Say, "M28_Priya_Lena", Step::Pages}, {1.4, K::Say, "M28_Priya_Pint", Step::Pages}}); }
		if (In.Page >= 2 && Once(Table28))
		{
			Tell({{0.8, K::Say, "M28_Eli_Table", Step::Pages}, {0.8, K::Say, "M28_Priya_Minus", Step::Pages}, {1.2, K::Say, "M28_Priya_Lake", Step::Pages}});
		}
		if (In.Page >= 3 && Once(Third28))
		{
			Tell({{1.2, K::Say, "M28_Eli_Page", Step::Pages}, {2.2, K::Say, "M28_Priya_Again", Step::Pages}, {0.9, K::Say, "M28_Eli_Knows", Step::Pages}, {2.4, K::Say, "M28_Priya_Water", Step::Pages},
				{2.0, K::Say, "M28_Eli_List", Step::Pages}, {1.6, K::Say, "M28_Priya_Photo", Step::Pages}});
		}
		if (In.Glare > Blinds)
		{
			Blinds = In.Glare;
			if (Once(Glare28)) { Tell({{0.6, K::Say, "M28_Eli_Glare", Step::Pages}, {0.7, K::Say, "M28_Priya_Side", Step::Pages}}); }
		}
		if (In.Shots >= 1 && In.Shots < PageCount && Once(Shot28)) { Tell({{0.5, K::Say, "M28_Eli_Shot", Step::Pages}}); }
		if (In.Shots >= PageCount && Has(Third28) && Beats.empty() && !In.bSpoken && Once(All28)) { Tell({{0.8, K::Say, "M28_Priya_All", Step::Pages}, {1.6, K::Say, "M28_Priya_Up", Step::Pages}}); }
		if (Has(All28) && Beats.empty() && !In.bSpoken && Quiet > 1.5 && Once(Leaves28)) { Out.push_back(Only28(K::Leave, 2)); }
		break;
	case Step::Line:
		if (In.bHung && Once(Hang28)) { Tell({{0.4, K::Say, "M28_Eli_Hang", Step::Line}}); }
		break;
	case Step::Falls:
		if (In.bStruck && Once(Struck28)) { Beats.clear(); Tell({{1.6, K::Say, "M28_Priya_Struck", Step::Falls}}); }
		if (!In.bStruck) { Told &= ~(1ull << Struck28); }
		break;
	case Step::Cut:
		if (In.bEnd && Once(End28))
		{
			Tell({{0.6, K::Say, "M28_Eli_Cut", Step::Cut}, {1.4, K::Radio, "M28_Moss_Told", Step::Cut}, {0.6, K::Say, "M28_Priya_Who", Step::Cut}, {0.5, K::Radio, "M28_Moss_Men", Step::Cut}, {0.9, K::Radio, "M28_Moss_Set", Step::Cut},
				{0.0, K::GoesDead, "", Step::Cut}, {1.6, K::Say, "M28_Eli_Moss", Step::Cut}, {2.4, K::Say, "M28_Priya_How", Step::Cut}, {1.0, K::Say, "M28_Eli_Ours", Step::Cut}});
		}
		if (Has(End28) && Beats.empty() && !In.bSpoken && Quiet > 1.5 && Once(Dead28)) { Out.push_back(Only28(K::Leave, 3)); }
		break;
	case Step::Hide:
		if (In.bUnderEdge && Once(Voices28))
		{
			Tell({{0.8, K::Whisper, "M28_Eli_Stop", Step::Hide}, {0.9, K::Whisper, "M28_Priya_Many", Step::Hide}, {1.4, K::Whisper, "M28_Eli_Four", Step::Hide}, {1.0, K::Whisper, "M28_Priya_Book", Step::Hide}});
		}
		if (In.Hidden > 0 && Once(Hidden28))
		{
			static const char* const Where28[] = {"M28_Eli_Helmet", "M28_Eli_Sock", "M28_Priya_Case", "M28_Eli_Crack"};
			Beats.clear();
			Tell({{0.6, K::Whisper, Where28[std::min(In.Hidden, 4) - 1], Step::Hide}});
			if (In.Hidden == 4 && Once(Number28)) { Tell({{1.0, K::Whisper, "M28_Priya_Number", Step::Hide}, {0.8, K::Whisper, "M28_Eli_Number", Step::Hide}}); }
		}
		break;
	case Step::Rim:
		if (Clock > 1.2 && Once(Talk28)) { Out.push_back(Only28(K::Talks)); }
		break;
	case Step::Closed:
		if (In.bGate && Once(Gate28)) { LampIn = 1.0; Tell({{0.6, K::Say, "M28_Moss_Lights", Step::Closed}}); }
		if (Lamps >= 3 && Once(Dark28)) { Tell({{0.8, K::Say, "M28_Eli_Lamp", Step::Closed}, {0.7, K::Say, "M28_Moss_Coat", Step::Closed}}); }
		if (Lamps >= LampCount && Beats.empty() && !In.bSpoken && Quiet > 2.0 && Once(Label28))
		{
			Tell({{0.2, K::Say, "M28_Moss_That", Step::Closed}, {1.6, K::Say, "M28_Priya_No", Step::Closed}, {1.8, K::Say, In.bTaken ? "M28_Eli_LabelTaken" : "M28_Eli_Label", Step::Closed}, {0.9, K::Say, "M28_Moss_Label", Step::Closed},
				{2.4, K::Say, "M28_Priya_Plan", Step::Closed}, {0.8, K::Say, "M28_Eli_Where", Step::Closed}, {1.2, K::Say, "M28_Moss_Church", Step::Closed}, {1.2, K::Say, "M28_Eli_Vicar", Step::Closed}, {0.7, K::Say, "M28_Moss_Vicar", Step::Closed}});
		}
		if (Has(Label28) && Beats.empty() && !In.bSpoken) { Once(Plan28); }
		break;
	default: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	if (Beats.empty() || In.bSpoken || Quiet < Beats.front().Wait) { return; }
	Cue C;
	C.Kind = Beats.front().Kind;
	C.Text = Beats.front().Text;
	C.Number = Beats.front().Number;
	Beats.erase(Beats.begin());
	Out.push_back(C);
	Quiet = 0.0;
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Follow: return Help28(!In.bStaff ? "Read the staff" : !In.bAtWall ? "Follow the numbers downstream" : "Both slings onto the first bolt");
	case Step::Wall: return Help28(In.bFell ? "" : In.Along < 0.35 ? "One sling to the next bolt, then the other" : "");
	case Step::Crack: return Help28(!In.bLast ? "To the last number" : !In.bSeenYellow ? "Look at the rock beside it" : "Reach in");
	case Step::Pages: return Help28(In.Page < 1 ? "Open it" : In.Page < PageCount ? "Turn the page" : In.Shots < PageCount ? "A picture of every page, one that can be read" : "");
	case Step::Line: return Help28(!In.bAtLine ? "To the haul line" : !In.bHung ? "Hang the box on it" : "Pull three times");
	case Step::Falls: return Help28("");
	case Step::Cut: return Help28(!In.bEnd ? "Look at the end of the rope" : "");
	case Step::Hide: return Help28(!In.bUnderEdge ? "Up, quietly" : In.Hidden < 1 ? "Find a place for the notebook" : "Over the edge");
	case Step::Rim: return Help28("");
	case Step::Closed: return Help28(!In.bGate ? "Out, to the others" : "");
	default: return Help28("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(FirstOf(In.Place), Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In, Out);
	if (Now == Step::Wall && In.bBackAtStart && Has(Fell28))
	{
		// from the first bolt again
		Told &= ~((1ull << Fell28) | (1ull << Middle28));
		Slips = In.Held;
	}
	if (Now == Step::Closed && Has(Gate28) && Lamps < LampCount && (LampIn -= Dt) <= 0.0)
	{
		LampIn = T.LampEvery;
		Out.push_back(Only28(CueKind::LampOut, ++Lamps));
	}
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(In, Out);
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
}  // namespace TD::Mission::Notes
