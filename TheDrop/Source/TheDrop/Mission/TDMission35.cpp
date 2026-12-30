// THE DROP - mission 3.5 "Bathtub Ring", see the header.
#include "TDMission35.h"

#include <algorithm>

namespace TD::Mission::Ring35
{
namespace
{
const char* const Names35[] = {"camp", "walk", "line", "up", "ring", "call", "down", "done"};
enum Once35
{
	Asked35, Half35, There35, Three35, Flown1, Flown2, Flown3, Pull35, Creaks35, Flake35, Ledge35, Eye35, Rope35, Climb35, First35, Hook35, Read1, Read2, Loose35, Good35, At35, Photo35, Core35, Call35, Foot35
};

Cue Help35(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names35[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names35[I]) { return static_cast<Step>(I); }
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
	case Step::Camp:
		Tell({{2.2, K::Say, "M35_Priya_Slept", Step::Camp}, {0.8, K::Say, "M35_Eli_Slept", Step::Camp}, {1.6, K::Hers, "M35_Lena_Box", Step::Camp}, {0.6, K::Say, "M35_Priya_Which", Step::Camp}, {0.6, K::Hers, "M35_Lena_Ring", Step::Camp},
			{1.2, K::Radio, "M35_Theo_Eyes", Step::Camp}, {0.6, K::Say, "M35_Priya_High", Step::Camp}, {0.8, K::Say, "M35_Eli_Column", Step::Camp}});
		break;
	case Step::Walk: break;
	case Step::Line: Tell({{0.8, K::Say, "M35_Eli_There", Step::Line}, {0.7, K::Radio, "M35_Theo_Up", Step::Line}, {1.0, K::Radio, "M35_Moss_Cord", Step::Line}, {0.7, K::Radio, "M35_Theo_Where", Step::Line}, {0.8, K::Say, "M35_Eli_Three", Step::Line}}); break;
	case Step::Up: break;
	case Step::Ring: Tell({{0.6, K::Say, "M35_Eli_Ring", Step::Ring}, {0.6, K::Say, "M35_Priya_Photo", Step::Ring}}); break;
	case Step::Call: Beats.clear(); Tell({{T.Stillness, K::Echo, "", Step::Call}}); break;
	case Step::Down: break;
	case Step::Done: { Cue C; C.Kind = K::Done; Out.push_back(C); } break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Half35, There35, Climb35, At35, Call35, Foot35, Foot35 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	if (Next >= Step::Up) { Cue C; C.Kind = CueKind::RopeUp; Out.push_back(C); }
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Camp: return Clock > 4.0 && bSilent;
	case Step::Walk: return In.Away < ColumnNear && bSilent;
	case Step::Line: return Has(Rope35) && bSilent;
	case Step::Up: return Has(Good35) && bSilent && In.High > RingLow - 1.2;
	case Step::Ring: return Has(Core35) && bSilent && Quiet > 1.0;
	case Step::Call: return Has(Call35) && bSilent && Quiet > 1.0;
	case Step::Down: return In.bFree && In.bBoxed && Has(Foot35) && bSilent && Quiet > 2.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Camp: break;
	case Step::Walk:
		if (In.Away < 56.0 && bSilent && Once(Half35)) { Tell({{0.6, K::Say, "M35_Eli_Prints", Step::Walk}, {0.9, K::Hers, "M35_Lena_Prints", Step::Walk}}); }
		break;
	case Step::Line:
		if (In.Cord == CordState::Lies || In.Cord == CordState::Holds)
		{
			if (In.Over == Hold::Flake && Once(Flown1)) { Tell({{0.2, K::Radio, "M35_Moss_Flake", Step::Line}}); }
			if (In.Over == Hold::Ledge && Once(Flown2)) { Tell({{0.2, K::Radio, "M35_Moss_Ledge", Step::Line}}); }
			if (In.Over == Hold::Eye && Once(Flown3)) { Tell({{0.2, K::Radio, "M35_Moss_Eye", Step::Line}}); }
			if (In.Cord == CordState::Lies && Beats.empty() && Once(Pull35)) { Tell({{0.6, K::Radio, "M35_Theo_Pull", Step::Line}}); }
		}
		if (In.Cord == CordState::Creaks && In.Over == Hold::Flake && Once(Creaks35)) { Beats.clear(); Tell({{0.0, K::Say, "M35_Eli_Flake", Step::Line}}); }
		if (In.Cord == CordState::Slid && In.Over == Hold::Flake && Once(Flake35))
		{
			Beats.clear();
			Tell({{1.4, K::Say, "M35_Priya_Flake", Step::Line}, {0.8, K::Say, "M35_Eli_All", Step::Line}, {0.8, K::Radio, "M35_Theo_Flake", Step::Line}});
		}
		if (In.Cord == CordState::Slid && In.Over == Hold::Ledge && Once(Ledge35)) { Beats.clear(); Tell({{0.6, K::Say, "M35_Eli_Ledge", Step::Line}, {0.7, K::Radio, "M35_Theo_Ledge", Step::Line}}); }
		if (In.Cord == CordState::Holds && Once(Eye35))
		{
			Tell({{0.3, K::Say, "M35_Eli_Eye", Step::Line}, {0.7, K::Radio, In.Wrong == 0 ? "M35_Theo_Lucky" : "M35_Theo_Learnt", Step::Line}});
		}
		if (Has(Eye35) && bSilent && Beats.empty() && Once(Rope35)) { Tell({{0.8, K::RopeUp, "", Step::Line}}); }
		break;
	case Step::Up:
		if (In.bOnRope && Once(Climb35)) { Tell({{0.6, K::Say, "M35_Eli_Up", Step::Up}}); }
		if (In.bAtLine && Once(First35)) { Tell({{0.3, K::Say, "M35_Eli_First", Step::Up}, {0.8, K::Hers, "M35_Lena_First", Step::Up}, {0.5, K::Say, "M35_Eli_Tape", Step::Up}, {0.5, K::Hers, "M35_Lena_Hook", Step::Up}}); }
		if (In.bHooked && In.bAtLine && In.High > 3.0 && In.Reads == 0 && Once(Hook35)) { Tell({{0.2, K::Say, "M35_Eli_Second", Step::Up}, {0.5, K::Hers, "M35_Lena_Far", Step::Up}}); }
		if (In.Reads >= 1 && Once(Read1)) { Tell({{0.2, K::Say, In.bLoose ? "M35_Eli_Loose" : "M35_Eli_Read", Step::Up}, {0.8, K::Hers, "M35_Lena_All", Step::Up}, {0.8, K::Say, "M35_Priya_Why", Step::Up}}); }
		if (In.Reads >= 2 && Once(Read2)) { Tell({{0.2, K::Say, "M35_Eli_Same", Step::Up}}); }
		if (In.bLoose && In.Reads >= 2 && Once(Loose35)) { Tell({{0.2, K::Say, "M35_Eli_Loose", Step::Up}, {0.6, K::Hers, "M35_Lena_Loose", Step::Up}}); }
		if (In.bGood && Once(Good35))
		{
			Tell({{0.2, K::Say, "M35_Eli_Third", Step::Up}, {0.9, K::Hers, "M35_Lena_There", Step::Up}, {1.0, K::Say, "M35_Priya_Weeks", Step::Up}, {0.6, K::Hers, "M35_Lena_Hours", Step::Up}, {0.8, K::Say, "M35_Priya_Hours", Step::Up},
				{1.0, K::Radio, "M35_Moss_Plate", Step::Up}, {1.2, K::Hers, "M35_Lena_Oil", Step::Up}});
		}
		break;
	case Step::Ring:
		if (In.bPhoto && Once(Photo35)) { Tell({{0.3, K::Say, "M35_Eli_Photo", Step::Ring}, {0.8, K::Say, "M35_Priya_Drill", Step::Ring}}); }
		if (In.bCore && Once(Core35))
		{
			Tell({{0.6, K::Say, "M35_Eli_Core", Step::Ring}, {0.6, K::Radio, "M35_Moss_Rock", Step::Ring}, {1.0, K::Hers, "M35_Lena_Tenth", Step::Ring}, {1.2, K::Say, "M35_Eli_Sum", Step::Ring}, {1.0, K::Say, "M35_Priya_Sum", Step::Ring},
				{1.2, K::Hers, "M35_Lena_Over", Step::Ring}, {1.0, K::Say, "M35_Eli_Over", Step::Ring}, {1.2, K::Hers, "M35_Lena_Then", Step::Ring}});
		}
		break;
	case Step::Call: break;
	case Step::Down:
		if (In.bFree && In.bBoxed && Once(Foot35)) { Tell({{1.2, K::Radio, "M35_Theo_Quiet", Step::Down}, {1.0, K::Say, "M35_Priya_Echo", Step::Down}, {0.8, K::Radio, "M35_Theo_Echo", Step::Down}}); }
		break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	if (Beats.empty() || In.bSpoken || Quiet < Beats.front().Wait) { return; }
	Cue C;
	C.Kind = Beats.front().Kind;
	C.Text = Beats.front().Text;
	Beats.erase(Beats.begin());
	Out.push_back(C);
	Quiet = 0.0;
	if (C.Kind == CueKind::Echo && Once(Call35))
	{
		using K = CueKind;
		Tell({{4.6, K::Say, "M35_Priya_Who", Step::Call}, {1.2, K::Say, "M35_Eli_Nobody", Step::Call}, {1.0, K::Radio, "M35_Moss_Not", Step::Call}, {1.8, K::Say, "M35_Eli_Mine", Step::Call}, {0.8, K::Say, "M35_Priya_When", Step::Call},
			{1.2, K::Say, "M35_Eli_Yesterday", Step::Call}, {1.8, K::Say, "M35_Priya_Takes", Step::Call}, {0.8, K::Say, "M35_Eli_Know", Step::Call}, {2.2, K::Hers, "M35_Lena_Down", Step::Call}});
	}
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Walk: return Help35("Over the floor to the nearest column");
	case Step::Line:
		if (Has(Rope35)) { return Help35(""); }
		if (In.Cord == CordState::Bag || In.Cord == CordState::Slid) { return Help35("Look at where the cord is to go, and tell Moss"); }
		if (In.Cord == CordState::Lies) { return Help35("Pull on the cord, and keep pulling. Not from underneath"); }
		return Help35("");
	case Step::Up:
		if (!In.bOnRope) { return Help35("Onto the rope: [R]. Then climb: hold [F]", "Onto the rope: hold (X). Then climb: RT"); }
		if (Has(Good35)) { return Help35("Up to the ring"); }
		if (!In.bHooked) { return Help35(In.bAtLine ? "Hook the tape on the white line" : "Up, and look for thin white lines"); }
		return Help35(In.bAtLine ? "Read the tape" : In.bLoose ? "Every line, one after the other" : "On to the next white line");
	case Step::Ring: return Help35(!In.bPhoto ? "A picture of the ring" : !In.bCore ? "A core out of the ring" : "");
	case Step::Down: return Help35(!In.bFree ? "Change over with [E], once for every step, then hold it: down. On the floor, off the rope: [X]" : !In.bBoxed ? "The core into its box" : "",
		!In.bFree ? "Change over with LT, once for every step, then hold it: down. On the floor, off the rope: hold (X)" : "");
	default: return Help35("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Camp, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In);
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
}  // namespace TD::Mission::Ring35
