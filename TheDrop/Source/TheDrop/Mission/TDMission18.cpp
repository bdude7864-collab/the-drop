// THE DROP - mission 1.8 "Cordon", the logic. See TDMission18.h.
#include "TDMission18.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Cordon
{
namespace
{
const char* const Names18[] = {"list", "paper", "clip", "descend", "lowest", "mud", "tag", "below", "first", "second", "hold", "third", "last", "edge", "carrick", "gate", "night", "done"};

Cue Say18(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Act18(CueKind Kind, double Number)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}

// A number between 0 and 1 that is always the same for the same place in the row.
double Chance(int I, int Which)
{
	const double V = std::sin(I * 127.1 + Which * 311.7 + 17.0) * 43758.5453;
	return V - std::floor(V);
}
}  // namespace

const char* StepName(Step S)
{
	return Names18[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names18[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

std::vector<Mission::Beat> Mission::Opening(Step S)
{
	using K = CueKind;
	switch (S)
	{
	case Step::List:
		return {{2.5, K::Say, "M18_Moss_Morning", 0, Step::List}, {0.5, K::Say, "M18_Eli_Morning", 0, Step::List}, {0.4, K::Say, "M18_Moss_Ruiz", 0, Step::List}};
	case Step::Clip:
		return {{0.6, K::Say, "M18_Ruiz_Rope", 0, Step::Clip}, {0.5, K::Radio, "M18_Moss_Clip", 0, Step::Descend}};
	case Step::Lowest:
		return {{0.6, K::Radio, "M18_Eli_Last", 0, Step::Lowest}, {0.3, K::Radio, "M18_Moss_Last", 0, Step::Lowest}};
	case Step::Mud:
		return {{1.0, K::Radio, "M18_Eli_Other", 0, Step::Mud}, {0.3, K::Radio, "M18_Moss_Other", 0, Step::Mud}, {0.3, K::Radio, "M18_Eli_Mud", 0, Step::Mud}};
	case Step::Tag:
		return {{0.8, K::Radio, "M18_Eli_Tag", 0}, {0.6, K::Radio, "M18_Moss_Tag", 0}, {0.6, K::Radio, "M18_Eli_Lime", 0}, {0.7, K::Radio, "M18_Moss_Theo", 0}, {0.8, K::Radio, "M18_Theo_Which", 0},
			{0.6, K::Radio, "M18_Eli_Which", 0}, {1.1, K::Radio, "M18_Theo_Up", 0}};
	case Step::First:
		return {{2.4, K::Knocks, "", 3.0}, {2.2, K::Radio, "M18_Moss_Knock", 0}, {1.2, K::Radio, "M18_Eli_Knock", 0}, {0.7, K::Radio, "M18_Theo_Come", 0}};
	case Step::Second:
		return {{0.8, K::Early, "", 0}, {1.0, K::Radio, "M18_Ruiz_Early", 0, Step::Second}, {0.5, K::Radio, "M18_Eli_Early", 0, Step::Second}};
	case Step::Hold:
		return {{0.7, K::Radio, "M18_Eli_Rope", 0, Step::Hold}, {0.2, K::Radio, "M18_Ruiz_Hands", 0, Step::Third}};
	case Step::Third:
		return {{0.4, K::Radio, "M18_Eli_Clipped", 0}, {0.8, K::Radio, "M18_Ruiz_Names", 0}};
	case Step::Last:
		return {{0.6, K::Radio, "M18_Moss_Three", 0, Step::Last}};
	case Step::Edge:
		return {{0.6, K::Radio, "M18_Eli_All", 0, Step::Edge}, {0.4, K::Radio, "M18_Moss_All", 0, Step::Edge}};
	case Step::Gate:
		return {{1.2, K::Say, "M18_Ruiz_Home", 0, Step::Gate}, {0.6, K::Say, "M18_Joyce_Hands", 0, Step::Gate}, {0.6, K::Say, "M18_Okafor_Milk", 0, Step::Gate}};
	case Step::Night:
		return {{0.2, K::Shut, "", 0}, {2.6, K::Evening, "", 0}, {4.5, K::Ring, "", 3.0}};
	default:
		return {};
	}
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	const Step Before = Now;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	// what was still being said is said first, as long as it still fits
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const std::vector<Beat> More = Opening(Next);
	// a tug on the rope does not wait until somebody has finished
	Beats.insert(Next == Step::Hold ? Beats.begin() : Beats.end(), More.begin(), More.end());
	if (Next == Step::Hold)
	{
		HoldLeft = T.PullFor;
		Out.push_back(Act18(CueKind::Pull, 0.35));
	}
	if (Before == Step::Hold && Next != Step::Hold) { Out.push_back(Act18(CueKind::Pull, 0.0)); }
	if (Next == Step::Done) { Out.push_back(Act18(CueKind::Done, 0.0)); }
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Marks = Next > Step::Descend ? 3 : 0;
	Slips = 0;
	bSecondTold = bThirdTold = Next > Step::Below;
	bStickTold = false;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bDeep = In.Below > 40.0;
	switch (Now)
	{
	case Step::List: return In.bListed || In.bPaper || In.bOnRope;
	case Step::Paper: return In.bPaper || In.bOnRope;
	case Step::Clip: return In.bOnRope;
	case Step::Descend: return In.ToLowest <= T.AtLowest || In.Out > 0;
	case Step::Lowest: return In.Out > 0;
	case Step::Mud: return In.MudOff >= MudPieces;
	case Step::Tag: return In.bTagRead && Beats.empty() && !In.bSpoken;
	case Step::Below: return (bSecondTold && bThirdTold && Beats.empty() && !In.bSpoken) || (!bDeep && In.Out > 0);      // who climbs away from it has seen enough
	case Step::First: return In.Out > 1;
	case Step::Second: return In.bHalfOut || In.Out > 2;
	case Step::Hold: return In.bClippedBack || In.Out > 2;
	case Step::Third: return In.Out > 2;
	case Step::Last: return In.Out >= Anchors;
	case Step::Edge: return In.bUp;
	case Step::Carrick: return In.Chosen != Choice::None;
	case Step::Gate: return In.bOutside;
	case Step::Night: return In.bPicked && Marks > 3 && Beats.empty() && !In.bSpoken;
	case Step::Done: return false;
	}
	return false;
}

// What happens within a step and has a line of its own.
void Mission::Listen(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	if (Now == Step::Descend)
	{
		// the hole by daylight: three places that he remarks on, and each only while he is about there
		if (Marks == 0 && In.Below > 9.0)
		{
			Marks = 1;
			for (const char* L : {"M18_Eli_Across", "M18_Moss_Across", "M18_Eli_Spoon"}) { Beats.push_back({0.5, K::Radio, L, 0, Step::Descend}); }
		}
		if (Marks == 1 && In.Below > 27.0)
		{
			Marks = 2;
			for (const char* L : {"M18_Eli_Kettle", "M18_Moss_Kettle"}) { Beats.push_back({0.5, K::Radio, L, 0, Step::Descend}); }
		}
		if (Marks == 2 && In.Below > T.Dusk)
		{
			Marks = 3;
			for (const char* L : {"M18_Eli_Dusk", "M18_Moss_Dusk", "M18_Eli_Any"}) { Beats.push_back({0.4, K::Radio, L, 0, Step::Lowest}); }
		}
	}
	if (Now == Step::Below)
	{
		if (In.bSawSecond && !bSecondTold)
		{
			bSecondTold = true;
			Beats.push_back({0.4, K::Radio, "M18_Eli_Second", 0, Step::Below});
		}
		if (In.bSawThird && bSecondTold && !bThirdTold)      // from above the lamp may find the third first; he counts all the same
		{
			bThirdTold = true;
			for (const char* L : {"M18_Eli_Third", "M18_Theo_Far", "M18_Eli_Far"}) { Beats.push_back({0.6, K::Radio, L, 0, Step::Below}); }
		}
	}
	if (In.bStick && !bStickTold)
	{
		// not for the radio
		bStickTold = true;
		Beats.insert(Beats.begin(), {0.9, K::Say, "M18_Eli_Stick", 0});
	}
	if (Now == Step::Hold)
	{
		const double Before = HoldLeft;
		HoldLeft -= Dt * T.Clock;
		const double Half = T.PullFor * 0.5;
		if (Before > Half && HoldLeft <= Half && Slips == 0) { Out.push_back(Act18(K::Pull, 1.0)); }
		if (HoldLeft <= 0.0)
		{
			Out.push_back(Act18(K::Slip, Slips == 0 ? T.SlipCm : T.SlipCm * 0.5));
			if (Slips == 0) { Beats.insert(Beats.begin(), {0.8, K::Radio, "M18_Eli_Slip", 0, Step::Hold}); }
			++Slips;
			HoldLeft = T.PullAgain;
		}
	}
	if (Now == Step::Night && In.bPicked && Marks < 4)
	{
		Marks = 4;
		Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [](const Beat& B) { return B.Kind == K::Ring; }), Beats.end());
		Beats.push_back({0.8, K::Phone, "M18_Priya_Name", 0});
		Beats.push_back({0.9, K::Phone, "M18_Priya_Permit", 0});
		Beats.push_back({0.6, K::Say, "M18_Eli_Permit", 0});
		Beats.push_back({0.8, K::Phone, "M18_Priya_Question", 0});
		Beats.push_back({1.0, K::Phone, "M18_Priya_Rope", 0});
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
	case Step::List: return Say18("Ruiz is at the board, by the fire engine");
	case Step::Paper: return Say18("Talk to the man from the council: E", "Talk to the man from the council: X");
	case Step::Clip: return Say18("Clip on to your rope at the edge");
	case Step::Descend: return Say18("Down to the lowest anchor, over the shelf where the bus lay");
	case Step::Lowest: return Say18("Take the anchor out: hold E", "Take the anchor out: hold X");
	case Step::Mud: return Say18("Wipe the mud away");
	case Step::Tag: return Say18("Look at the tag");
	case Step::Below: return Say18("Look down past the end of the shelf");
	case Step::First: return Say18("Up. The next anchor is at the lower ledge: take it out as well");
	case Step::Second: return Say18("The next anchor");
	case Step::Hold: return Say18("Clip back in: hold E", "Clip back in: hold X");
	case Step::Third: return Say18("Now the anchor can come out");
	case Step::Last: return Say18("One more, under the edge");
	case Step::Edge: return Say18("Over the edge");
	case Step::Carrick: return Say18("Somebody is waiting to talk to you");
	case Step::Gate: return Say18("Out through the gate");
	case Step::Night: return In.bPicked ? Say18("") : Say18("Pick up: E", "Pick up: X");
	default: return Say18("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::List, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
	}
	Listen(Dt, In, Out);
	if (Now == Step::Done || In.bBusy) { return Out; }
	// whoever has seconds to clip back in is told at once, whatever is being said
	const bool bUrgent = Now == Step::Hold;
	if (!bUrgent && (!Beats.empty() || In.bSpoken)) { return Out; }
	const Cue C = Help(Now, In);
	if (C.Text != HelpFor)
	{
		HelpFor = C.Text;
		HelpIn = bUrgent ? 0.0 : (std::min)(HelpIn, T.StartDelay);
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !C.Text.empty())
	{
		HelpIn = bUrgent ? 6.0 : T.RemindEvery;
		Out.push_back(C);
	}
	return Out;
}

double StickGlow(double Seconds)
{
	if (Seconds < 0.0) { return 0.0; }
	// a row of rounds, each a dark time and a flicker after it; the row repeats after 64 of them (about 22 minutes)
	constexpr int Rounds = 64;
	static const std::vector<double> Ends = [] {
		std::vector<double> V;
		double At = 0.0;
		for (int I = 0; I < Rounds; ++I)
		{
			At += 13.0 + 16.0 * Chance(I, 1) + 0.5 + 1.0 * Chance(I, 2);
			V.push_back(At);
		}
		return V;
	}();
	const double In = std::fmod(Seconds, Ends.back());
	const int I = static_cast<int>(std::upper_bound(Ends.begin(), Ends.end(), In) - Ends.begin());
	if (I >= Rounds) { return 0.0; }
	const double Long = 0.5 + 1.0 * Chance(I, 2);
	const double U = (In - (Ends[I] - Long)) / Long;      // 0 to 1 through the flicker
	if (U < 0.0) { return 0.0; }
	// it catches twice or three times, each time a little less, and dies away
	const int Beats = 2 + static_cast<int>(2.0 * Chance(I, 3));
	const double Phase = U * Beats - std::floor(U * Beats);
	const double Rise = (std::min)(1.0, Phase / 0.12);
	const double Fall = std::exp(-3.2 * (std::max)(0.0, Phase - 0.12));
	const double Out = (std::min)(1.0, (1.0 - U) / 0.10);
	return (0.55 + 0.45 * Chance(I, 4)) * (1.0 - 0.45 * U) * Rise * Fall * Out;
}
}  // namespace TD::Mission::Cordon
