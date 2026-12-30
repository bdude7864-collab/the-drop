// THE DROP - mission 1.7 "The Corner Shop", the logic. See TDMission17.h.
#include "TDMission17.h"

#include <algorithm>

namespace TD::Mission::CornerShop
{
namespace
{
const char* const Names17[] = {"ring", "street", "wade", "shutter", "under", "voice", "empty", "shove", "hatch", "down", "okafor", "box", "climb", "out", "back", "clip", "word", "self", "done"};
const char* const Prices17[InFreezer] = {"M17_Okafor_Peas", "M17_Okafor_Fish", "M17_Okafor_Ice", "M17_Okafor_Lamb"};

Cue Say17(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S)
{
	return Names17[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names17[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

std::vector<Mission::Beat> Mission::Opening(Step S)
{
	using K = CueKind;
	switch (S)
	{
	case Step::Ring:
		return {{2.0, K::Radio, "M17_Moss_Cable", 0}, {0.5, K::Ring, "", 3}, {0.1, K::Lift, "", 0}, {0.9, K::Phone, "M17_Okafor_Closed", 0}, {0.3, K::Radio, "M17_Moss_Who", 0},
			{0.4, K::Phone, "M17_Okafor_Name", 0}, {0.3, K::Radio, "M17_Moss_Hurt", 0}, {0.4, K::Phone, "M17_Okafor_Cellar", 0}, {0.5, K::Phone, "M17_Okafor_Stock", 0},
			{0.6, K::Radio, "M17_Moss_Go", 0, Step::Wade}};
	case Step::Street:
		return {{1.6, K::Radio, "M17_Eli_Street", 0, Step::Wade}, {0.4, K::Radio, "M17_Moss_Street", 0, Step::Wade}};
	case Step::Wade:
		return {{0.8, K::Radio, "M17_Eli_Water", 0, Step::Wade}, {0.4, K::Radio, "M17_Moss_Water", 0, Step::Wade}, {0.6, K::Phone, "M17_Okafor_Line", 0, Step::Wade}, {4.0, K::Rings, "", 7.0, Step::Shutter},
			{1.8, K::Radio, "M17_Eli_Moved", 0, Step::Under}, {0.4, K::Radio, "M17_Moss_Moved", 0, Step::Empty}, {0.4, K::Radio, "M17_Eli_Fish", 0, Step::Empty}};
	case Step::Shutter:
		return {{0.4, K::Phone, "M17_Okafor_Shutter", 0, Step::Shutter}};
	case Step::Voice:
		return {{0.1, K::Bell, "", 1.0}, {1.4, K::Say, "M17_Okafor_Bell", 0, Step::Empty}, {0.4, K::Say, "M17_Eli_Where", 0, Step::Empty}, {0.4, K::Say, "M17_Okafor_Under", 0, Step::Empty}};
	case Step::Empty:
		return {{0.4, K::Say, "M17_Eli_Heavy", 0, Step::Empty}, {0.3, K::Say, "M17_Okafor_Full", 0, Step::Empty}};
	case Step::Hatch:
		return {{0.9, K::Say, "M17_Okafor_Loud", 0, Step::Down}};
	case Step::Climb:
		return {{0.7, K::Say, "M17_Eli_Glove", 0}, {0.5, K::Say, "M17_Okafor_Joyce", 0}, {0.5, K::Say, "M17_Eli_Safe", 0}, {0.6, K::Say, "M17_Okafor_Wants", 0}, {0.5, K::Lamp, "", 0},
			{0.3, K::Say, "M17_Okafor_Light", 0}};
	case Step::Out:
		return {{0.0, K::Rise, "", 20.0}, {1.2, K::Say, "M17_Okafor_Shelf", 0}};
	case Step::Back:
		return {{1.4, K::Radio, "M17_Moss_Winch", 0}, {4.0, K::Rings, "", 5.0}, {0.3, K::Look, "", 0}, {0.8, K::Say, "M17_Okafor_Cars", 0}, {0.5, K::Say, "M17_Eli_What", 0}, {1.0, K::Say, "M17_Okafor_Walk", 0},
			{3.5, K::Rings, "", 4.0}};
	case Step::Self:
		return {{1.0, K::Radio, "M17_Moss_You", 0}, {2.2, K::Bell, "", 0.35}, {1.8, K::Radio, "M17_Eli_Up", 0}};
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
	// what was still being said is said first, as long as it still fits
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const std::vector<Beat> More = Opening(Next);
	Beats.insert(Beats.end(), More.begin(), More.end());
	if (Next == Step::Done)
	{
		Cue C;
		C.Kind = CueKind::Done;
		Out.push_back(C);
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	TakenTold = Next > Step::Empty ? InFreezer : 0;
	CallsTold = 0;
	CalledAgo = 1000.0;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	switch (Now)
	{
	case Step::Ring: return (Beats.empty() && !In.bSpoken) || In.Depth > T.AtWater || In.bInShop;       // who walks on while they talk hears it on the way
	case Step::Street: return In.Depth > T.AtWater || In.bLifted || In.bInShop;
	case Step::Wade: return In.ToShop <= T.AtShop || In.bLifted || In.bInShop;
	case Step::Shutter: return In.bLifted || In.bInShop;
	case Step::Under: return In.bInShop;
	case Step::Voice: return In.ToFreezer <= T.AtFreezer || In.Taken > 0 || In.bShoved;
	case Step::Empty: return (In.Taken >= InFreezer && TakenTold >= InFreezer) || In.bShoved;
	case Step::Shove: return In.bShoved;
	case Step::Hatch: return In.bHatch;
	case Step::Down: return In.bInCellar;
	case Step::Okafor: return In.bAsked;
	case Step::Box: return In.bBox;
	case Step::Climb: return !In.bInCellar && In.bInShop && Clock > 0.5;
	case Step::Out: return In.bOut;
	case Step::Back: return In.ToLine <= T.AtLine && In.Behind <= T.Together;
	case Step::Clip: return In.bClipped;
	case Step::Word: return In.bEnded && In.bUp;
	case Step::Self: return In.bSelf;
	case Step::Done: return false;
	}
	return false;
}

// What happens within a step and has a line of its own.
void Mission::Listen(double Dt, const Input& In)
{
	using K = CueKind;
	CalledAgo += Dt;
	if (Now == Step::Empty && In.Taken > TakenTold)
	{
		// one price for each; whoever is quick gets them one after the other
		while (TakenTold < (std::min)(In.Taken, InFreezer))
		{
			Beats.push_back({0.2, K::Say, Prices17[TakenTold], 0, Step::Hatch});
			++TakenTold;
			if (TakenTold == 2)
			{
				Beats.push_back({0.4, K::Say, "M17_Eli_Adding", 0, Step::Shove});
				Beats.push_back({0.4, K::Say, "M17_Okafor_Adding", 0, Step::Shove});
			}
		}
	}
	if (Now == Step::Back && In.bCalls && CalledAgo >= T.CallAgain && Beats.size() < 3)
	{
		CalledAgo = 0.0;
		Beats.insert(Beats.begin(), {0.0, K::Say, CallsTold % 2 == 0 ? "M17_Okafor_Wait" : "M17_Okafor_Wait2", 0});
		++CallsTold;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	if (Beats.empty() || Quiet < Beats.front().Wait || In.bSpoken) { return; }
	Cue C;
	C.Kind = Beats.front().Kind;
	C.Text = Beats.front().Text;
	C.Number = Beats.front().Number;
	Out.push_back(C);
	Beats.erase(Beats.begin());
	Quiet = 0.0;
}

Cue Mission::Help(Step S, const Input& In)
{
	switch (S)
	{
	case Step::Street: return Say17("Down the street, to the shop with the light over it");
	case Step::Wade: return Say17("Wade along the white line. It is deeper at the kerbs");
	case Step::Shutter: return Say17("Lift the shutter over the door: hold E", "Lift the shutter over the door: hold X");
	case Step::Under: return Say17("In, under the shutter");
	case Step::Voice: return Say17("He is under the floor, at the back of the shop");
	case Step::Empty: return Say17("Empty the freezer: hold E", "Empty the freezer: hold X");
	case Step::Shove: return Say17("Push the freezer off the hatch");
	case Step::Hatch: return Say17("Open the hatch");
	case Step::Down: return Say17("Climb down to him");
	case Step::Okafor: return Say17("Talk to Mr Okafor: E", "Talk to Mr Okafor: X");
	case Step::Box: return Say17("Take the box");
	case Step::Climb: return Say17("Up again, he comes after you");
	case Step::Out: return Say17("Out, under the shutter");
	case Step::Back: return In.Behind > 6.0 ? Say17("Wait for Mr Okafor. He has the light") : Say17("Lead him back to the line. Not too fast");
	case Step::Clip: return Say17("Clip Mr Okafor in");
	case Step::Word: return In.bEnded ? Say17("") : Say17("He wants a word");
	case Step::Self: return Say17("Clip yourself in");
	default: return Say17("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Ring, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
	}
	Listen(Dt, In);
	if (Now == Step::Done || !Beats.empty() || In.bSpoken || In.bBusy) { return Out; }
	const Cue C = Help(Now, In);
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
}  // namespace TD::Mission::CornerShop
