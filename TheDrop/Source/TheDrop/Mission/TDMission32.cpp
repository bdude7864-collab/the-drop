// THE DROP - mission 3.2 "Night Work", see the header.
#include "TDMission32.h"

#include <algorithm>

namespace TD::Mission::NightWork
{
namespace
{
const char* const Names32[] = {"tape", "level", "drill", "window", "wait", "shelf", "gap", "eye", "man", "heading", "done"};
enum Once32
{
	Left32, Egg32, Mud32, Noise32, Puddle32, Drill32, Through32, Gone32, People32, Camera32, Forty32, Rod32, See32, Tub32, Lamp32, Quiet32, Rock32, Floor32, Eye32, Over32, Rope32, Man32, ManUp32, Named32, In32, Tags32, Box32, Shot32, Seen32
};

Cue Help32(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only32(CueKind Kind)
{
	Cue C;
	C.Kind = Kind;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names32[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names32[I]) { return static_cast<Step>(I); }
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
	case Step::Tape:
		Tell({{2.4, K::Say, "M32_Priya_Glow", Step::Tape}, {0.8, K::Say, "M32_Eli_Strips", Step::Tape}, {0.7, K::Radio, "M32_Ruiz_Find", Step::Tape}, {0.6, K::Say, "M32_Eli_Trouble", Step::Tape},
			{0.9, K::Radio, "M32_Moss_Tape", Step::Tape}, {1.0, K::Say, "M32_Priya_Turn", Step::Tape}});
		break;
	case Step::Level: break;
	case Step::Drill: Beats.clear(); Out.push_back(Only32(K::DrillComes)); break;
	case Step::Window: break;
	case Step::Wait: Tell({{1.0, K::Whisper, "M32_Priya_Sit", Step::Wait}}); break;
	case Step::Shelf: Tell({{0.6, K::Whisper, "M32_Priya_Stones", Step::Shelf}}); break;
	case Step::Gap: Tell({{0.4, K::Whisper, "M32_Eli_NoFloor", Step::Gap}, {0.8, K::Whisper, "M32_Priya_Rail", Step::Gap}, {0.9, K::Whisper, "M32_Eli_Rail", Step::Gap}}); break;
	case Step::Eye: Tell({{0.8, K::Whisper, "M32_Priya_Rather", Step::Eye}}); break;
	case Step::Man: break;
	case Step::Heading: Beats.clear(); break;
	case Step::Done: Out.push_back(Only32(K::Done)); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	Stones = 0;
	Enter(Next, Out);
	return Out;
}

Step Mission::Again()
{
	// the window until he has been behind the tub, then the tub, then the near side of the gap, then the foot of the last piece
	const Step Back = Now <= Step::Shelf ? Step::Shelf : Now == Step::Gap ? Step::Gap : Now == Step::Eye ? Step::Eye : Step::Man;
	std::vector<Cue> Nothing;
	Enter(Back, Nothing);
	Beats.clear();
	Told &= ~((1ull << Seen32) | (1ull << Eye32) | (1ull << Over32) | (1ull << Rope32) | (1ull << Man32) | (1ull << ManUp32) | (1ull << Named32));
	Stones = 0;
	Tell({{1.6, CueKind::Whisper, "M32_Priya_Again", Back}});
	return Back;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Tape: return In.bMud && In.bLevel;
	case Step::Level: return In.bUnderDrill;
	case Step::Drill: return Has(Gone32) && bSilent;
	case Step::Window: return Has(Camera32) && In.bLampOff && bSilent;
	case Step::Wait: return In.Adapted >= 1.0 && Has(See32) && bSilent;
	case Step::Shelf: return In.Along >= GapAt - 1.5;
	case Step::Gap: return In.Along >= GapEnds;
	case Step::Eye: return Has(Over32) && In.bEyeOver && bSilent;
	case Step::Man: return In.bManGone && Has(Named32) && In.bIn;
	case Step::Heading: return Has(Shot32) && bSilent && Quiet > 1.6;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	if (In.bSeen && Now >= Step::Shelf && Now <= Step::Man && Once(Seen32))
	{
		Beats.clear();
		Tell({{0.3, K::FromAbove, Now == Step::Eye ? "M32_Rim_Light" : "M32_Rim_You", Step::Done}});
	}
	if (In.Stones > Stones && Now >= Step::Shelf)
	{
		Stones = In.Stones;
		if (In.bHeard && Once(Rock32)) { Tell({{0.6, K::FromAbove, "M32_Rim_Rock", Step::Eye}}); }
		else if (!In.bHeard && Once(Quiet32)) { Tell({{0.8, K::Whisper, "M32_Eli_Nobody", Step::Eye}}); }
	}
	switch (Now)
	{
	case Step::Tape:
		if (In.Bare == 1 && Clock > 4.0 && bSilent && Once(Left32)) { Tell({{0.6, K::Say, "M32_Priya_Left", Step::Tape}}); }
		if (In.Bare == 0 && bSilent && Once(Egg32)) { Tell({{0.6, K::Say, "M32_Eli_Egg", Step::Tape}, {1.2, K::Say, "M32_Priya_Oh", Step::Tape}}); }
		if (In.bMud && Once(Mud32)) { Tell({{0.8, K::Say, "M32_Priya_Mud", Step::Level}}); }
		break;
	case Step::Level:
		if (Clock > 7.0 && Once(Noise32)) { Tell({{0.4, K::Say, "M32_Eli_Noise", Step::Level}, {1.4, K::Say, "M32_Priya_NotMine", Step::Level}, {2.6, K::Say, "M32_Eli_Puddle", Step::Level}}); }
		break;
	case Step::Drill:
		if (Clock > 1.0 && Once(Drill32)) { Tell({{0.0, K::Shout, "M32_Priya_Back", Step::Drill}}); }
		if (In.bDrillThrough && Once(Through32)) { Tell({{1.0, K::Shout, "M32_Eli_Drill", Step::Drill}, {0.8, K::Shout, "M32_Priya_Pump", Step::Drill}}); }
		if (In.bDrillGone && Once(Gone32))
		{
			Tell({{1.2, K::Say, "M32_Eli_Up", Step::Drill}, {1.0, K::Say, "M32_Priya_One", Step::Drill}, {2.2, K::Say, "M32_Eli_Song", Step::Window}, {1.0, K::Say, "M32_Priya_Song", Step::Window}, {0.7, K::Say, "M32_Eli_Always", Step::Window}});
		}
		break;
	case Step::Window:
		if (In.bWindow && Once(People32))
		{
			Beats.clear();
			Tell({{0.3, K::Whisper, "M32_Priya_Lamp", Step::Window}, {1.4, K::Whisper, "M32_Eli_Hole", Step::Window}, {1.6, K::Whisper, "M32_Eli_People", Step::Window}, {0.8, K::Radio, "M32_Moss_Nights", Step::Window},
				{1.2, K::Whisper, "M32_Priya_Bat", Step::Window}, {0.8, K::Radio, "M32_Moss_Camera", Step::Window}, {0.7, K::Whisper, "M32_Eli_New", Step::Window}, {0.6, K::Radio, "M32_Moss_Moves", Step::Window}});
		}
		if (Has(People32) && bSilent) { Once(Camera32); }
		break;
	case Step::Wait:
		if (In.Adapted > 0.25 && Once(Forty32)) { Tell({{0.6, K::Whisper, "M32_Priya_Forty", Step::Wait}, {1.4, K::Whisper, "M32_Priya_Rod", Step::Wait}}); }
		if (In.Adapted > 0.6 && Once(Rod32)) { Tell({{1.0, K::Whisper, "M32_Priya_Loud", Step::Wait}, {1.6, K::Whisper, "M32_Eli_Counting", Step::Wait}, {0.7, K::Whisper, "M32_Priya_Dark", Step::Wait}}); }
		if (In.Adapted >= 1.0 && Once(See32)) { Tell({{0.8, K::Whisper, "M32_Eli_See", Step::Wait}, {1.0, K::Whisper, "M32_Eli_Tub", Step::Wait}}); }
		break;
	case Step::Shelf:
		if (In.LampIn < 5.0 && In.LampIn > 0.5 && In.Along > 1.0 && !In.bCovered && Once(Lamp32)) { Tell({{0.0, K::Whisper, "M32_Priya_LampComes", Step::Shelf}}); }
		break;
	case Step::Eye:
		if (In.Along >= EyeAt && Once(Eye32))
		{
			Out.push_back(Only32(K::EyeComes));
			Tell({{0.8, K::Whisper, "M32_Priya_Coming", Step::Eye}, {0.8, K::Whisper, "M32_Eli_Not", Step::Eye}, {0.5, K::Whisper, "M32_Priya_Talking", Step::Eye}});
		}
		if (In.bEyeOver && Has(Eye32) && Once(Over32)) { Tell({{1.4, K::Whisper, "M32_Eli_Looked", Step::Eye}, {0.8, K::Whisper, "M32_Priya_Wall", Step::Eye}}); }
		break;
	case Step::Man:
		if (In.Along >= ManAt - 6.0 && Once(Rope32))
		{
			Out.push_back(Only32(K::ManComes));
			Tell({{1.0, K::Whisper, "M32_Eli_Rope", Step::Man}, {0.4, K::Whisper, "M32_Priya_Still", Step::Man}});
		}
		if (In.bManHere && Once(Man32))
		{
			Tell({{1.6, K::His, "M32_Man_Rock", Step::Man}, {1.8, K::His, "M32_Man_Knees", Step::Man}, {3.0, K::His, "M32_Man_Number", Step::Man}, {2.4, K::His, "M32_Man_Nine", Step::Man}, {3.2, K::His, "M32_Man_Lena", Step::Man},
				{4.0, K::His, "M32_Man_Nothing", Step::Man}});
		}
		if (Has(Man32) && bSilent && Once(ManUp32)) { Out.push_back(Only32(K::ManGoes)); }
		if (In.bManGone && Once(Named32)) { Tell({{1.6, K::Whisper, "M32_Priya_Name", Step::Heading}, {1.0, K::Whisper, "M32_Eli_Knew", Step::Heading}, {1.0, K::Whisper, "M32_Priya_Phil", Step::Heading}}); }
		break;
	case Step::Heading:
		if (Once(In32)) { Tell({{1.0, K::Say, "M32_Eli_In", Step::Heading}, {0.8, K::Say, "M32_Priya_On", Step::Heading}}); }
		if (In.bTags && Once(Tags32)) { Tell({{0.6, K::Say, "M32_Eli_Ten", Step::Heading}}); }
		if (In.bBox && Once(Box32))
		{
			Tell({{0.8, K::Say, "M32_Eli_Box", Step::Heading}, {0.9, K::Say, "M32_Priya_Gauge", Step::Heading}, {1.4, K::Say, "M32_Eli_Down", Step::Heading}, {1.2, K::Say, "M32_Priya_Screen", Step::Heading},
				{1.4, K::Say, "M32_Eli_Carrick", Step::Heading}, {0.9, K::Say, "M32_Priya_Knows", Step::Heading}, {1.6, K::Say, "M32_Priya_Shot", Step::Heading}});
		}
		if (In.bShot && Has(Box32) && bSilent && Once(Shot32)) { Tell({{1.4, K::Radio, "M32_Ruiz_Eleven", Step::Heading}, {1.2, K::Say, "M32_Eli_One", Step::Heading}}); }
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
	Beats.erase(Beats.begin());
	Out.push_back(C);
	Quiet = 0.0;
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Tape: return Help32(In.Bare > 0 ? "Black tape over everything that shines" : !In.bMud ? "Mud on her helmet" : "Along the level");
	case Step::Level: return Help32("Along the level");
	case Step::Drill: return Help32("");
	case Step::Window: return Help32(!In.bWindow ? "On, to the end of the level" : !In.bLampOff ? "Lamp off: [L]" : "", !In.bWindow ? "" : !In.bLampOff ? "Lamp off: up on the pad" : "");
	case Step::Wait: return Help32("Stand still, and let your eyes get used to it");
	case Step::Shelf: return Help32(!In.bLampOff ? "Lamp off" : In.LampIn < 6.0 && !In.bCovered ? "Behind something, or stand quite still" : "Along the shelf while it is loud");
	case Step::Gap: return Help32("Over on the rail");
	case Step::Eye: return Help32(In.Along < EyeAt ? "On" : In.bEyeOver ? "" : "Do not move");
	case Step::Man: return Help32(In.bManHere && !In.bManGone ? "Do not move" : In.bManGone ? "Into the heading" : "On, to the heading");
	case Step::Heading: return Help32(!In.bLampOff && !In.bTags ? "Look for her numbers" : !In.bTags ? "Lamp on" : !In.bBox ? "What is that on the floor?" : !In.bShot ? "A picture of it, one that can be read" : "");
	default: return Help32("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Tape, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In, Out);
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
}  // namespace TD::Mission::NightWork
