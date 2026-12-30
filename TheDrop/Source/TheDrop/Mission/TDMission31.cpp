// THE DROP - mission 3.1 "The Back Door", see the header.
#include "TDMission31.h"

#include <algorithm>

namespace TD::Mission::BackDoor
{
namespace
{
const char* const Names31[] = {"crypt", "plate", "stone", "anchors", "lip", "brick", "bolt", "timbers", "breath", "refuge", "bottom", "done"};
enum Once31
{
	Paper31, Pennies31, Deep31, Right31, Beam31, Ring31, Cracked31, Pillar31, Tomb31, Point31, Check31, Over31, Lean31, Under31, Hollow31, Shaken31, Good31, Flour31, Grey31, Out31, Across31, Nought31,
	Beams31, Leaned31, Sixty31, Dropped31, Turn31, Hole31, In31, One31, Two31, Drinks31, Eases31, Second31, Down31, Board31, Free31, Told31
};

Cue Help31(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only31(CueKind Kind)
{
	Cue C;
	C.Kind = Kind;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names31[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names31[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

bool Mission::HasNought() const { return Has(Nought31); }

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
	case Step::Crypt:
		Tell({{2.0, K::Say, "M31_Moss_Feet", Step::Crypt}, {0.8, K::Say, "M31_Eli_Vicar", Step::Crypt}, {0.6, K::Say, "M31_Moss_Mower", Step::Crypt}, {2.0, K::Say, "M31_Ruiz_Varga", Step::Crypt},
			{0.6, K::Say, "M31_Eli_Supposed", Step::Crypt}, {0.7, K::Say, "M31_Ruiz_Church", Step::Crypt}, {1.6, K::Say, "M31_Priya_Paper", Step::Crypt}});
		break;
	case Step::Plate: Tell({{0.4, K::Say, "M31_Ruiz_Bar", Step::Plate}}); break;
	case Step::Stone:
		Tell({{1.4, K::Say, "M31_Eli_Pennies", Step::Stone}, {0.7, K::Say, "M31_Priya_Iron", Step::Stone}, {1.2, K::Say, "M31_Eli_Deep", Step::Stone}, {0.8, K::Radio, "M31_Theo_Book", Step::Stone},
			{0.6, K::Say, "M31_Eli_Said", Step::Stone}, {0.5, K::Radio, "M31_Theo_Looked", Step::Stone}});
		break;
	case Step::Anchors: Tell({{0.8, K::Say, "M31_Ruiz_Two", Step::Anchors}, {0.8, K::Radio, "M31_Theo_Knock", Step::Anchors}}); break;
	case Step::Lip: Tell({{0.6, K::Say, "M31_Eli_Point", Step::Lip}}); break;
	case Step::Brick: Tell({{2.4, K::Say, "M31_Priya_Hold", Step::Brick}, {0.8, K::Say, "M31_Eli_Strip", Step::Brick}}); break;
	case Step::Bolt: Tell({{0.5, K::Say, "M31_Eli_Under", Step::Bolt}, {1.4, K::Radio, "M31_Theo_Dust", Step::Bolt}}); break;
	case Step::Timbers: break;
	case Step::Breath: break;
	case Step::Refuge: break;
	case Step::Bottom: break;
	case Step::Done: Out.push_back(Only31(K::Done)); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	Counts = Refused = Pulled = 0;
	Enter(Next, Out);
	if (Next > Step::Bolt) { Told |= 1ull << Nought31; }
	return Out;
}

void Mission::Again()
{
	std::vector<Cue> Nothing;
	Enter(Step::Breath, Nothing);
	Beats.clear();
	Told &= ~((1ull << Turn31) | (1ull << Hole31) | (1ull << In31));
	Told |= 1ull << Dropped31;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Crypt: return Has(Paper31) && bSilent;
	case Step::Plate: return In.bPlate;
	case Step::Stone: return Has(Right31) && bSilent;
	case Step::Anchors: return (In.Tied & GoodAnchors) == GoodAnchors && In.bPoint;
	case Step::Lip: return In.bOnRope;
	case Step::Brick: return In.Depth > 14.6;
	case Step::Bolt: return In.bAcross;
	case Step::Timbers: return In.Depth >= PaperDrops && Has(Nought31);
	case Step::Breath: return In.bInRefuge && Has(Turn31);
	case Step::Refuge: return In.bBreathOver && In.bSecond;
	case Step::Bottom: return Has(Free31) && bSilent && Quiet > 2.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	switch (Now)
	{
	case Step::Crypt:
		if (In.bAtPaper && Once(Paper31))
		{
			Tell({{0.6, K::Say, "M31_Eli_Paper", Step::Crypt}, {0.7, K::Say, "M31_Priya_Stands", Step::Crypt}, {1.4, K::Say, "M31_Moss_Bells", Step::Crypt}, {0.7, K::Say, "M31_Priya_Fire", Step::Crypt},
				{0.8, K::Say, "M31_Ruiz_Warm", Step::Crypt}});
		}
		break;
	case Step::Stone:
		if (In.Counts > Counts)
		{
			Counts = In.Counts;
			if (In.bCount && Once(Right31)) { Tell({{0.8, K::Radio, "M31_Theo_Right", Step::Stone}, {1.0, K::Say, "M31_Eli_Bag", Step::Stone}}); }
			else if (!In.bCount) { Tell({{0.6, K::Radio, "M31_Theo_Again", Step::Stone}}); }
		}
		break;
	case Step::Anchors:
		if ((In.Knocked & Beam) != 0 && Once(Beam31)) { Tell({{0.3, K::Say, "M31_Eli_Beam", Step::Anchors}}); }
		if ((In.Knocked & WallRing) != 0 && Once(Ring31)) { Tell({{0.3, K::Say, "M31_Eli_Ring", Step::Anchors}}); }
		if ((In.Knocked & Cracked) != 0 && Once(Cracked31)) { Tell({{0.3, K::Say, "M31_Eli_Cracked", Step::Anchors}}); }
		if ((In.Knocked & Pillar) != 0 && Once(Pillar31)) { Tell({{0.6, K::Say, "M31_Eli_Pillar", Step::Anchors}}); }
		if ((In.Knocked & Tomb) != 0 && Once(Tomb31)) { Tell({{0.4, K::Say, "M31_Eli_Tomb", Step::Anchors}, {0.8, K::Say, "M31_Moss_Edmund", Step::Anchors}}); }
		if (In.Refused > Refused) { Refused = In.Refused; Tell({{0.2, K::Say, "M31_Ruiz_No", Step::Anchors}}); }
		break;
	case Step::Lip:
		if (In.bPad && Once(Check31)) { Out.push_back(Only31(K::Checks)); Tell({{0.6, K::Say, "M31_Ruiz_Check", Step::Lip}, {1.0, K::Say, "M31_Ruiz_Saw", Step::Lip}}); }
		break;
	case Step::Brick:
		if (In.Depth > 3.0 && Once(Over31)) { Tell({{0.8, K::Say, "M31_Eli_Brick", Step::Brick}}); }
		if (In.Depth > 7.0 && Once(Lean31)) { Tell({{0.8, K::Radio, "M31_Theo_Lean", Step::Bolt}}); }
		break;
	case Step::Bolt:
		if ((In.Tapped & Hollow) != 0 && Once(Hollow31)) { Tell({{0.2, K::Say, "M31_Eli_Hollow", Step::Bolt}}); }
		if ((In.Tapped & Shaken) != 0 && Once(Shaken31)) { Tell({{0.2, K::Say, "M31_Eli_Shaken", Step::Bolt}}); }
		if ((In.Tapped & Sound) != 0 && Once(Good31)) { Tell({{0.5, K::Say, "M31_Eli_Good", Step::Bolt}}); }
		if (In.bDust && In.bGoodDust && Once(Flour31)) { Tell({{0.2, K::Say, "M31_Eli_Flour", Step::Bolt}}); }
		if (In.bDust && !In.bGoodDust && Once(Grey31)) { Tell({{0.2, K::Say, "M31_Eli_Grey", Step::Bolt}}); }
		if (In.Pulled > Pulled)
		{
			Pulled = In.Pulled;
			if (Once(Out31))
			{
				Beats.clear();
				Tell({{0.4, K::Shout, "M31_Eli_Out", Step::Bolt}, {0.8, K::Radio, "M31_Theo_Colour", Step::Bolt}, {0.7, K::Say, "M31_Eli_Colour", Step::Bolt}, {0.6, K::Radio, "M31_Theo_Colour2", Step::Bolt}});
			}
		}
		break;
	case Step::Timbers:
		if (Once(Across31)) { Tell({{0.8, K::Say, "M31_Eli_Over", Step::Timbers}}); }
		if (Has(Across31) && Beats.empty() && !In.bSpoken && Clock > 3.0 && Once(Nought31))
		{
			Out.push_back(Only31(K::Finds));
			Tell({{1.2, K::Say, "M31_Eli_Soot", Step::Timbers}, {1.4, K::Radio, "M31_Priya_Nought", Step::Timbers}, {1.8, K::Say, "M31_Eli_Hanger", Step::Timbers}, {0.9, K::Radio, "M31_Theo_Hanger", Step::Timbers},
				{1.2, K::Radio, "M31_Ruiz_Back", Step::Timbers}});
		}
		if (In.Depth > 24.0 && Has(Nought31) && Once(Beams31)) { Tell({{0.8, K::Say, "M31_Eli_Beams", Step::Timbers}, {0.6, K::Radio, "M31_Theo_Beams", Step::Timbers}}); }
		if (In.Leaned > 0 && Once(Leaned31)) { Tell({{0.1, K::Shout, "M31_Eli_Leaned", Step::Timbers}, {1.2, K::Say, "M31_Eli_Count", Step::Timbers}, {1.8, K::Radio, "M31_Theo_Nothing", Step::Timbers}}); }
		if (In.Depth > 58.0 && Once(Sixty31)) { Tell({{0.6, K::Say, "M31_Eli_Sixty", Step::Timbers}}); }
		break;
	case Step::Breath:
		if (Once(Dropped31))
		{
			Beats.clear();
			Tell({{1.0, K::Say, "M31_Eli_Dropped", Step::Breath}, {1.6, K::Radio, "M31_Priya_Dropped", Step::Breath}, {1.6, K::Say, "M31_Eli_Quiet", Step::Breath}, {1.8, K::Radio, "M31_Moss_Upstairs", Step::Breath},
				{0.6, K::Radio, "M31_Ruiz_Nobody", Step::Breath}, {0.8, K::Radio, "M31_Moss_Organ", Step::Breath}});
		}
		if (Beats.empty() && !In.bSpoken && Clock > 2.0 && Once(Turn31)) { Out.push_back(Only31(K::Turns)); Tell({{0.6, K::Shout, "M31_Priya_Down", Step::Breath}}); }
		if (Has(Turn31) && Clock > 4.0 && In.Depth > RefugeAt - 4.0 && Once(Hole31)) { Tell({{0.2, K::Shout, "M31_Eli_Hole", Step::Breath}}); }
		break;
	case Step::Refuge:
		if (Once(In31)) { Beats.clear(); Tell({{0.6, K::Say, "M31_Eli_In", Step::Refuge}}); }
		if (In.Passed >= 1 && Once(One31)) { Tell({{0.7, K::Say, "M31_Eli_One", Step::Refuge}}); }
		if (In.Passed >= 2 && Once(Two31)) { Tell({{0.6, K::Say, "M31_Eli_Two", Step::Refuge}}); }
		if (In.Passed >= 2 && Once(Drinks31)) { Tell({{1.2, K::Radio, "M31_Priya_Drinks", Step::Refuge}, {0.7, K::Radio, "M31_Theo_Stay", Step::Refuge}}); }
		if (In.bBreathOver && Once(Eases31)) { Tell({{0.6, K::Radio, "M31_Priya_Eases", Step::Bottom}, {0.8, K::Radio, "M31_Moss_Stopped", Step::Bottom}}); }
		if (In.bSecond && Once(Second31)) { Tell({{0.6, K::Say, "M31_Eli_Second", Step::Bottom}}); }
		break;
	case Step::Bottom:
		if (In.bBottom && Once(Down31)) { Tell({{0.8, K::Say, "M31_Eli_Down", Step::Bottom}}); }
		if (In.bBoard && Once(Board31))
		{
			Tell({{0.6, K::Say, "M31_Eli_Board", Step::Bottom}, {1.6, K::Radio, "M31_Priya_Forty", Step::Bottom}, {0.9, K::Say, "M31_Eli_Tells", Step::Bottom}, {0.7, K::Radio, "M31_Priya_Tells", Step::Bottom}});
		}
		if (In.bFree && In.bBoard && Beats.empty() && !In.bSpoken && Once(Free31)) { Tell({{0.8, K::Say, "M31_Eli_Free", Step::Bottom}, {1.6, K::Radio, "M31_Ruiz_Door", Step::Bottom}}); }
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
	case Step::Crypt: return Help31(!In.bAtPaper ? "To Dr Shah" : "");
	case Step::Plate: return Help31("Take the ring");
	case Step::Stone: return Help31("Let a stone go: hold [E], and let go when you hear it land", "Let a stone go: hold (X), and let go when you hear it land");
	case Step::Anchors:
		if ((In.Knocked & GoodAnchors) != GoodAnchors) { return Help31("Knock on whatever could hold you"); }
		return Help31((In.Tied & GoodAnchors) != GoodAnchors ? "A sling round each of the two that rang" : "Tie the two together before the edge");
	case Step::Lip: return Help31(!In.bPad ? "The carpet over the edge" : !In.bChecked ? "Stand still" : "Onto the rope, and over the edge");
	case Step::Brick: return Help31("Down, to the end of the brick");
	case Step::Bolt:
		if ((In.Tapped & Sound) == 0) { return Help31("Knock on the rock on the far side"); }
		return Help31(!In.bDust ? "Drill where it rang" : "The bolt in, and the rope over it");
	case Step::Timbers: return Help31(Has(Nought31) ? "Down" : "");
	case Step::Breath: return Help31(Has(Turn31) ? "Down, and into the hole in the wall" : "");
	case Step::Refuge: return Help31(In.bSecond ? "" : (In.Tapped2 & Sound) == 0 ? "Knock on the rock in here" : "Drill, bolt, and the rope over it");
	case Step::Bottom: return Help31(!In.bBottom ? "Down" : !In.bBoard ? "Read the board" : !In.bFree ? "Off the rope" : "");
	default: return Help31("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Crypt, Out);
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
}  // namespace TD::Mission::BackDoor
