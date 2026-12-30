// THE DROP - mission 2.1 "Permit", the logic. See TDMission21.h.
#include "TDMission21.h"

#include <algorithm>

namespace TD::Mission::Permit
{
namespace
{
const char* const Names21[] = {"meet", "ramp", "brink", "set", "table", "proof", "evening", "go", "done"};

Cue Say21(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Act21(CueKind Kind, double Number = 0.0)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}
}  // namespace

const char* StepName(Step S)
{
	return Names21[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names21[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

std::vector<Mission::Beat> Mission::Opening(Step S)
{
	using K = CueKind;
	switch (S)
	{
	case Step::Meet:
		return {{3.0, K::Say, "M21_Eli_Gate", 0, Step::Meet}};
	case Step::Ramp:
		return {{0.8, K::Say, "M21_Priya_Weeks", 0, Step::Ramp}, {0.6, K::Say, "M21_Eli_Why", 0, Step::Ramp}, {0.5, K::Say, "M21_Priya_Door", 0, Step::Ramp}, {0.9, K::Say, "M21_Priya_Deck", 0, Step::Ramp}};
	case Step::Set:
		return {{0.4, K::Say, "M21_Priya_Four", 0, Step::Set}, {0.7, K::Radio, "M21_Moss_Van", 0, Step::Set}};
	case Step::Table:
		return {{0.8, K::Say, "M21_Priya_Table", 0, Step::Table}, {0.5, K::Say, "M21_Moss_Table", 0, Step::Table}};
	case Step::Proof:
		return {{1.2, K::Say, "M21_Priya_Tag", 0, Step::Proof}};
	case Step::Evening:
		return {{1.0, K::Say, "M21_Moss_Tea", 0, Step::Evening}};
	case Step::Go:
		return {{0.8, K::Say, "M21_Priya_Time", 0, Step::Go}, {0.7, K::Say, "M21_Moss_Late", 0, Step::Go}};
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
	if (Next == Step::Table) { Out.push_back(Act21(CueKind::Bulbs)); }
	if (Next == Step::Done) { Out.push_back(Act21(CueKind::Done)); }
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	const bool bSet = Next > Step::Set;
	bPower = bForecast = bRopes = bLost = bFlawTold = bCutTold = bSet;
	if (bSet && Lit < Plugs)
	{
		for (int I = 0; I < Plugs; ++I) { Out.push_back(Act21(CueKind::Bay, I)); }
		Out.push_back(Act21(CueKind::Forecast));
	}
	Lit = bSet ? Plugs : 0;
	StillFor = 0.0;
	Refused = 0;
	bAccepted = Next > Step::Table;
	bTagTold = Next > Step::Proof;
	bKettle = Next > Step::Evening;
	if (Next > Step::Table) { Out.push_back(Act21(CueKind::Bulbs)); }
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Meet: return In.bMet;
	case Step::Ramp: return In.bUp;
	case Step::Brink: return (In.ToBrink <= T.AtBrink && Clock >= T.Awe && bSilent) || HowManySet() > 0 || In.Plugged > 0 || In.Checked > 0 || In.bMast || In.bBox;
	case Step::Set: return HowManySet() == 4 && bSilent;
	case Step::Table: return bAccepted && bSilent;
	case Step::Proof: return In.Shown != Tag::Unknown && bTagTold && bSilent;
	case Step::Evening: return bKettle && In.bSat && Clock >= T.Sit && bSilent;
	case Step::Go: return In.bOnRope;
	case Step::Done: return false;
	}
	return false;
}

// What happens within a step and has a line, or a light, of its own.
void Mission::Listen(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	if (Now >= Step::Brink && Now <= Step::Set)
	{
		while (Lit < In.Plugged && Lit < Plugs)
		{
			Out.push_back(Act21(K::Bay, Lit));
			++Lit;
		}
		if (!bPower && Lit >= Plugs)
		{
			bPower = true;
			Tell({{0.8, K::Say, "M21_Priya_Light", 0, Step::Set}, {0.4, K::Radio, "M21_Moss_Tube", 0, Step::Set}});
		}
		if (In.bFlawFound && !bFlawTold)
		{
			bFlawTold = true;
			Tell({{0.3, K::Say, "M21_Eli_Flat", 0, Step::Set}, {0.4, K::Say, "M21_Priya_Flat", 0, Step::Set}});
		}
		if (In.bCut && !bCutTold)
		{
			bCutTold = true;
			Tell({{0.6, K::Say, "M21_Eli_Better", 0, Step::Set}});
		}
		if (!bRopes && In.Hung >= RopeCount && In.bCut)
		{
			bRopes = true;
			Tell({{0.6, K::Say, "M21_Priya_Ropes", 0, Step::Set}});
		}
		StillFor = In.bMast && In.MastOff <= T.MastWithin ? StillFor + Dt : 0.0;
		if (!bForecast && StillFor >= T.Still)
		{
			bForecast = true;
			Out.push_back(Act21(K::Forecast));
			Tell({{0.5, K::Say, "M21_Priya_Still", 0, Step::Set}, {0.6, K::Say, "M21_Priya_Six", 0, Step::Set}});
		}
		if (!bLost && In.bBox)
		{
			bLost = true;
			Tell({{0.6, K::Say, "M21_Eli_Box", 0, Step::Set}, {0.5, K::Say, "M21_Priya_Box", 0, Step::Set}});
		}
	}
	if (Now == Step::Table && In.bAsked && !bAccepted)
	{
		if (In.Faults <= 0) { bAccepted = true; }
		else if (++Refused == 3) { Tell({{1.2, K::Say, "M21_Moss_Third", 0, Step::Table}}); }
	}
	if (Now == Step::Proof && In.Shown != Tag::Unknown && !bTagTold)
	{
		bTagTold = true;
		if (In.Shown == Tag::OnTheWall) { Tell({{1.6, K::Say, "M21_Priya_Numbers", 0, Step::Proof}, {1.4, K::Say, "M21_Priya_Bottom", 0, Step::Proof}}); }
		else { Tell({{0.8, K::Say, "M21_Priya_Fine", 0, Step::Proof}}); }
	}
	if (Now == Step::Evening && In.bSat && !bKettle)
	{
		bKettle = true;
		Out.push_back(Act21(K::Kettle));
		Tell({{3.5, K::Say, "M21_Priya_Quiet", 0, Step::Evening}, {2.5, K::Say, "M21_Eli_Quiet", 0, Step::Evening}});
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

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Meet: return Say21("Round the back: somebody waits under the ramp");
	case Step::Ramp: return Say21("Up the ramp, with her");
	case Step::Brink: return Say21("");      // nothing to be done here but to look
	case Step::Set:
		if (In.bFlawFound && !In.bCut) { return Say21("Cut the bad place out: hold E", "Cut the bad place out: hold X"); }
		if (In.bMast && !bForecast) { return Say21("Turn the mast into the wind"); }
		return Say21(HowManySet() == 0 ? "Light, ropes, weather, lost property: begin where you like" : "What is left of the four things");
	case Step::Table: return Say21("Plan the way down at the table");
	case Step::Proof: return Say21("She has a question");
	case Step::Evening: return In.bSat ? Say21("") : Say21("Sit down for a minute");
	case Step::Go: return Say21("Clip in at the torn edge");
	default: return Say21("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Meet, Out);
	}
	// at the edge the clock only runs while he stands there, and in the evening only while he sits
	const bool bAway = (Now == Step::Brink && In.ToBrink > T.AtBrink) || (Now == Step::Evening && !In.bSat);
	Clock += bAway ? 0.0 : Dt;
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
}  // namespace TD::Mission::Permit
