// THE DROP - mission 1.6 "Aftershock", the logic. See TDMission16.h.
#include "TDMission16.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Aftershock
{
namespace
{
const char* const Names[] = {"front", "shake", "listen", "gap", "reach", "word", "prop", "wind", "clear", "splint", "strap", "pull", "out", "last", "done"};

Cue Say16(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S)
{
	return Names[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int i = 0; i <= static_cast<int>(Step::Done); ++i)
	{
		if (Name == Names[i]) { return static_cast<Step>(i); }
	}
	return Step::Done;
}

// ------------------------------------------------------------------ the prop
double SteelProp::GetLoad() const
{
	return (std::min)((std::max)((Turns - T.Slack) / T.Give, 0.0), 1.0);
}

void SteelProp::Tick(double Dt, bool bWinds)
{
	if (bHolds || Dt <= 0.0) { return; }
	if (KickedFor > 0.0)
	{
		KickedFor -= Dt;
		return;
	}
	if (bWinds)
	{
		Still = 0.0;
		Turns += Dt * T.Speed * (1.0 - 0.45 * GetLoad());      // the more it bears, the harder the collar
	}
	else { Still += Dt; }
	const double Load = GetLoad();
	if (Load >= 1.0)
	{
		bKick = true;
		KickedFor = T.Kicked;
		Turns = Still = 0.0;
		Heard = Creak = 0;
		return;
	}
	if (Heard < 1 && Load >= T.First) { Heard = Creak = 1; }
	if (Heard < 2 && Load >= T.Second) { Heard = Creak = 2; }
	bHolds = Heard == 2 && Still >= T.Rest;
}

// ------------------------------------------------------------------ the stretcher on its line
void Drag::Begin(double WayCm, double CatchesAtCm)
{
	Way = (std::max)(WayCm, 1.0);
	Catches = (std::min)((std::max)(CatchesAtCm, 0.0), Way);
	At = Speed = Clock = 0.0;
	bFreed = bPull = false;
}

void Drag::Tick(double Dt, bool bCalls, double AwayCm)
{
	if (Way <= 0.0 || Dt <= 0.0) { return; }
	const bool bGo = bCalls && AwayCm <= T.With && !IsCaught() && !IsThere();
	double Want = 0.0;
	if (bGo)
	{
		if (Clock <= 0.0) { bPull = true; }
		Clock += Dt;
		if (Clock < T.PullFor) { Want = T.Pull / T.PullFor * (1.0 - std::cos(6.283185307179586 * Clock / T.PullFor)); }
		if (Clock >= T.PullFor + T.GripFor) { Clock = 0.0; }
	}
	else { Clock = 0.0; }
	Speed += (Want - Speed) * (1.0 - std::exp(-Dt / 0.08));
	if (IsCaught() || IsThere()) { Speed = 0.0; }
	At = (std::min)(At + Speed * Dt, bFreed ? Way : Catches);
}

// ------------------------------------------------------------------ what is said when
std::vector<Mission::Beat> Mission::Opening(Step S)
{
	using K = CueKind;
	switch (S)
	{
	case Step::Front:
		return {{2.0, K::Radio, "M16_Theo_Two", 0}, {0.6, K::Radio, "M16_Moss_Ago", 0}, {1.2, K::Radio, "M16_Ruiz_Front", 0}};
	case Step::Shake:
		return {{0.2, K::Tremble, "", 0.22}, {1.3, K::Radio, "M16_Theo_Feel", 0}, {0.0, K::Blow, "", 1.0}, {8.5, K::Radio, "M16_Moss_Theo", 0},
			{1.6, K::Say, "M16_Ruiz_Still", 0}, {3.2, K::Clicks, "", 1}, {1.6, K::Radio, "M16_Moss_Key", 0}, {1.4, K::Clicks, "", 1}, {1.2, K::Radio, "M16_Moss_Hurt", 0},
			{1.2, K::Clicks, "", 1}, {1.4, K::Radio, "M16_Moss_Else", 0}, {4.2, K::Clicks, "", 3}, {2.6, K::Radio, "M16_Moss_Three", 0}};
	case Step::Gap:
		return {{0.8, K::Radio, "M16_Eli_Heard", 0}, {0.5, K::Say, "M16_Ruiz_Gap", 0}};
	case Step::Reach:
		return {{1.6, K::Say, "M16_Theo_In", 0}, {2.0, K::Say, "M16_Theo_Frame", 0}};
	case Step::Clear:
		return {{0.4, K::Say, "M16_Theo_Held", 0}};
	case Step::Splint:
		return {{0.9, K::Say, "M16_Theo_Foot", 0}};
	case Step::Strap:
		return {{0.6, K::Say, "M16_Theo_Tight", 0}, {0.8, K::Radio, "M16_Ruiz_Sled", 0}};
	case Step::Out:
		return {{0.3, K::Say, "M16_Theo_After", 0}};
	case Step::Last:
		return {{1.2, K::Say, "M16_Osei_Got", 0}};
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
	const std::vector<Beat> More = Opening(Next);
	Beats.insert(Beats.end(), More.begin(), More.end());       // what was still being said is said first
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
	CreaksTold = KicksTold = 0;
	bCaughtTold = bFreedTold = bPropTold = false;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	switch (Now)
	{
	case Step::Front: return In.ToFront <= T.Near || Clock >= T.Longest || In.bInside;
	case Step::Shake: return Beats.empty() && !In.bSpoken && Quiet > 0.4;
	case Step::Listen: return In.bHeard || In.bInside;
	case Step::Gap: return In.bInside;
	case Step::Reach: return (In.bInside && In.ToTheo <= T.ReachM) || In.bAsked;
	case Step::Word: return In.bAsked;
	case Step::Prop: return In.bStood;
	case Step::Wind: return In.bHolds;
	case Step::Clear: return In.bClear;
	case Step::Splint: return In.bSplinted;
	case Step::Strap: return In.bStrapped;
	case Step::Pull: return In.bThere;
	case Step::Out: return In.bOut;
	case Step::Last: return In.bEnded;
	case Step::Done: return false;
	}
	return false;
}

// What happens within a step and has a line of its own.
void Mission::Listen(const Input& In)
{
	using K = CueKind;
	if (Now == Step::Wind)
	{
		if (In.Kicks > KicksTold)
		{
			KicksTold = In.Kicks;
			CreaksTold = 0;
			Beats.clear();
			Beats.push_back({0.5, K::Say, "M16_Theo_Kick", 0});
		}
		if (In.Creaks == 1 && CreaksTold < 1)
		{
			CreaksTold = 1;
			Beats.clear();
			Beats.push_back({0.0, K::Say, "M16_Theo_One", 0});
		}
		if (In.Creaks >= 2 && CreaksTold < 2)
		{
			CreaksTold = 2;
			Beats.clear();
			Beats.push_back({0.0, K::Say, "M16_Theo_Leave", 0});
		}
	}
	if (Now == Step::Pull)
	{
		if (In.bCaught && !bCaughtTold)
		{
			// they stand still out there, and in the quiet there is something else
			bCaughtTold = true;
			Beats.push_back({0.2, K::Radio, "M16_Eli_Caught", 0});
			Beats.push_back({2.4, K::Knocks, "", 3});
			Beats.push_back({1.8, K::Say, "M16_Theo_Under", 0});
		}
		if (bCaughtTold && !In.bCaught && !bFreedTold)
		{
			bFreedTold = true;
			Beats.push_back({0.4, K::Tremble, "", 0.55});
			Beats.push_back({0.9, K::Say, "M16_Theo_Go", 0});
		}
		if (bFreedTold && In.Share > 0.82 && !bPropTold)
		{
			bPropTold = true;
			Beats.push_back({0.0, K::Slab, "", 0.8});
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
	C.Number = Beats.front().Number;
	Out.push_back(C);
	Beats.erase(Beats.begin());
	Quiet = 0.0;
}

Cue Mission::Help(Step S, const Input& In)
{
	switch (S)
	{
	case Step::Front: return Say16("Go to the door of Halloran Court");
	case Step::Listen: return Say16("Call him: H. Then listen", "Call him: hold D-pad left. Then listen");
	case Step::Gap: return Say16("There is a gap under the fallen balcony, left of the door");
	case Step::Reach: return In.ToTheo < 20.0 ? Say16("Keep low: Ctrl", "Keep low: B") : Say16("");
	case Step::Word: return Say16("Talk to Theo: E", "Talk to Theo: X");
	case Step::Prop: return Say16("Stand the prop under the edge of the slab");
	case Step::Wind: return Say16("Hold E to wind the collar. Stop at the second creak", "Hold X to wind the collar. Stop at the second creak");
	case Step::Clear: return Say16("Pull him clear");
	case Step::Splint: return Say16("Splint his leg");
	case Step::Strap: return Say16("Get him on the stretcher");
	case Step::Pull:
		if (In.bCaught) { return Say16("Lift the stretcher over the door frame"); }
		return Say16("Hold E at the stretcher and they pull. Stay with him", "Hold X at the stretcher and they pull. Stay with him");
	case Step::Out: return Say16("Out, after him");
	case Step::Last: return Say16("Theo wants a word");
	default: return Say16("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Front, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		const Step Next = static_cast<Step>(static_cast<int>(Now) + 1);
		if (Now == Step::Front) { Beats.clear(); }                    // nobody goes on chatting while the ground moves
		Enter(Next, Out);
	}
	Listen(In);
	if (Now == Step::Done || Now == Step::Shake || !Beats.empty() || In.bSpoken || In.bBusy) { return Out; }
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
}  // namespace TD::Mission::Aftershock
