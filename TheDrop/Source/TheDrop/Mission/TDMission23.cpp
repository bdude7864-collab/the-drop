// THE DROP - mission 2.3 "Under the Pavement", the logic. See TDMission23.h.
#include "TDMission23.h"

#include <algorithm>

namespace TD::Mission::Under
{
namespace
{
const char* const Names23[] = {"morning", "stone", "anchor", "open", "down", "below", "signs", "done"};

enum Once23 { Beam, BeamGone, Rolled, Chocked, Clip, War, Wiped, Nothing, Short, Through, Nails, Two, Shop, Row, Notice, Field, Lamp, Lit };

Cue Say23(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Act23(CueKind Kind, double Number = 0.0)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}
}  // namespace

const char* StepName(Step S)
{
	return Names23[static_cast<int>(S)];
}

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I < static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names23[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

std::vector<Knock::Thing> Things()
{
	return {{Knock::Answer::Rings, 40.0, false}, {Knock::Answer::Thuds, 1.2, false}, {Knock::Answer::Rings, 25.0, true}};
}

double Mission::RopeLength(int Rope) const
{
	if (Rope < 0 || Rope >= RopeCount) { return 0.0; }
	return Rope == 1 && Have.CutTo > 0.0 ? Have.CutTo : Ropes[Rope];
}

bool Mission::AtKnot(const Input& In) const
{
	return In.bOnRope && In.Rope >= 0 && !Reaches(In.Rope) && In.Depth >= Fall::Reach(RopeLength(In.Rope)) - 0.15;
}

bool Mission::MayOpen(const Input& In) const
{
	return Now == Step::Open && In.Open < Slabs && (In.Open == 0 || In.bClipped);
}

bool Mission::Once(int Which)
{
	const unsigned Bit = 1u << Which;
	if ((Told & Bit) != 0u) { return false; }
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
	case Step::Morning:
		Tell({{3.0, K::Say, "M23_Eli_Slept", Step::Morning}, {0.8, K::Say, "M23_Priya_Slept", Step::Morning}, {1.6, K::Say, "M23_Priya_Breathes", Step::Stone}});
		break;
	case Step::Stone: Tell({{1.0, K::Say, "M23_Priya_Stone", Step::Stone}}); break;
	case Step::Anchor: Tell({{1.0, K::Say, "M23_Priya_Hammer", Step::Anchor}}); break;
	case Step::Below: Tell({{1.6, K::Say, "M23_Eli_Boards", Step::Below}}); break;
	case Step::Done: Out.push_back(Act23(K::Done)); break;
	default: break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	Air.clear();
	bStarted = true;
	Told = 0;
	Landed = Next > Step::Stone ? 1 : 0;
	SlabsLanded = Next > Step::Open ? Slabs : 0;
	OpenWas = SlabsLanded;
	StonesWas = 0;
	bCalled = Next > Step::Below;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Morning: return In.bAtCrack && bSilent;
	case Step::Stone: return Landed > 0 && In.Rope >= 0 && bSilent;
	case Step::Anchor: return In.Anchors != nullptr && In.Anchors->IsGood() && bSilent;
	case Step::Open: return SlabsLanded >= Slabs && In.bClipped && bSilent;
	case Step::Down: return In.bFeet && In.bOff;
	case Step::Below: return bCalled && In.bHerDown && bSilent;
	case Step::Signs: return In.bRead[0] && In.bRead[1] && In.bRead[2] && bSilent && Clock >= T.Look;
	case Step::Done: return false;
	}
	return false;
}

// What has been let go of up here is heard down there, and that takes its time.
void Mission::Drops(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	for (; StonesWas < In.Stones; ++StonesWas) { Air.push_back({0.0, 0, false}); }
	for (; OpenWas < In.Open; ++OpenWas) { Air.push_back({0.0, OpenWas + 1, true}); }
	for (Falling& F : Air)
	{
		F.For += Dt;
		if (!F.bTouched && F.For >= Fall::Heard(0.9))
		{
			F.bTouched = true;
			Out.push_back(Act23(K::Touch));
		}
		if (F.For < Fall::Heard(Drop)) { continue; }
		Out.push_back(Act23(K::Land, F.What));
		if (F.What == 0)
		{
			++Landed;
			if (Landed == 1 && Now == Step::Stone)
			{
				Tell({{0.8, K::Say, "M23_Priya_Count", Step::Stone}, {0.7, K::Say, "M23_Eli_Of", Step::Stone}, {1.0, K::Say, "M23_Priya_Wood", Step::Stone}, {0.8, K::Say, "M23_Eli_Rope", Step::Anchor}});
			}
			continue;
		}
		++SlabsLanded;
		if (F.What == 1)
		{
			Tell({{0.8, K::Say, "M23_Priya_First", Step::Open}, {0.8, K::Radio, "M23_Moss_Noise", Step::Open}});
			if (Have.bRelay) { Tell({{0.6, K::Say, "M23_Eli_Noise", Step::Open}}); }
		}
	}
	Air.erase(std::remove_if(Air.begin(), Air.end(), [](const Falling& F) { return F.For >= Fall::Heard(Drop); }), Air.end());
}

// What happens within a step and has a line of its own.
void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	if (Now <= Step::Anchor && In.bBeamHit && Once(Beam)) { Tell({{0.8, K::Say, "M23_Priya_Thud", Step::Anchor}}); }
	if (Now == Step::Anchor)
	{
		if (In.bBeamGone && Once(BeamGone)) { Tell({{1.0, K::Say, "M23_Eli_Beam", Step::Anchor}}); }
		if (In.bCarRolled && Once(Rolled)) { Tell({{1.0, K::Say, "M23_Eli_Car", Step::Anchor}}); }
		if (In.Anchors != nullptr && In.Anchors->IsChocked(static_cast<int>(Tie::Car)) && In.Anchors->Get(static_cast<int>(Tie::Car)) == Knock::Set::State::Proven && Once(Chocked))
		{
			Tell({{0.8, K::Say, "M23_Eli_Brick", Step::Anchor}});
		}
		if (In.Anchors != nullptr && In.Anchors->IsGood() && Once(Two)) { Tell({{1.4, K::Say, "M23_Eli_Two", Step::Open}}); }
	}
	if (Now == Step::Open && In.Open > 0 && !In.bClipped && SlabsLanded > 0 && Once(Clip)) { Tell({{1.2, K::Say, "M23_Priya_Clip", Step::Open}}); }
	// whoever has clipped in need not hear it any more
	if (In.bClipped) { Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [](const Beat& B) { return B.Text == "M23_Priya_Clip"; }), Beats.end()); }
	if (Now == Step::Down)
	{
		if (In.bOnRope && In.Depth > 1.6 && Once(War)) { Tell({{0.0, K::Say, "M23_Priya_War", Step::Down}}); }
		if (In.bWiped && Once(Wiped)) { Tell({{0.6, K::Say, "M23_Eli_Carved", Step::Below}, {0.8, K::Say, "M23_Priya_Year", Step::Below}, {1.4, K::Say, "M23_Eli_Year", Step::Below}}); }
		if (In.bOnRope && In.Depth > WallsEnd + 1.2 && Once(Nothing)) { Tell({{0.6, K::Say, "M23_Eli_Nothing", Step::Down}, {0.7, K::Say, "M23_Priya_Nothing", Step::Down}}); }
		if (AtKnot(In) && Once(Short)) { Tell({{1.2, K::Say, "M23_Eli_Short", Step::Down}}); }
	}
	if (Now == Step::Below)
	{
		if (In.Through > 0 && Once(Through)) { Tell({{1.4, K::Say, "M23_Eli_Through", Step::Below}}); }
		if (In.Walked >= T.Nails && !bCalled)
		{
			bCalled = true;
			Tell({{0.5, K::Say, "M23_Eli_Nails", Step::Below}});
			Out.push_back(Act23(K::Come));
		}
		if (bCalled && In.bHerDown && Once(Nails))
		{
			if (!In.bWiped) { Tell({{1.4, K::Say, "M23_Priya_Missed", Step::Signs}}); }
			Tell({{1.4, K::Say, "M23_Priya_Down", Step::Signs}, {1.6, K::Radio, "M23_Moss_Under", Step::Signs}});
			if (Have.bRelay) { Tell({{0.8, K::Say, "M23_Eli_Under", Step::Signs}}); }
		}
	}
	if (Now == Step::Signs && Once(Lamp) && !In.bLamp) { Tell({{1.2, K::Say, "M23_Priya_Lamp", Step::Signs}}); }
	if (In.bLamp && Once(Lit)) { Tell({{0.9, K::Say, "M23_Eli_Lamp", Step::Signs}}); }
	if (Now == Step::Below || Now == Step::Signs)
	{
		static const char* const Reads[Signs] = {"M23_Priya_Sign", "M23_Eli_Row", "M23_Priya_NoLight"};
		for (int I = 0; I < Signs; ++I)
		{
			if (In.bRead[I] && Once(Shop + I)) { Tell({{1.0, K::Say, Reads[I], Step::Signs}}); }
		}
		if (Now == Step::Signs && In.bRead[0] && In.bRead[1] && In.bRead[2] && Have.bRelay && Once(Field))
		{
			Tell({{2.0, K::Radio, "M23_Joyce_Field", Step::Signs}, {1.2, K::Say, "M23_Priya_Field", Step::Signs}});
			Clock = 0.0;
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
	case Step::Morning: return Say23("Go to the crack in the road");
	case Step::Stone:
		if (!Air.empty()) { return Say23(""); }
		return Landed == 0 ? Say23("Drop a stone into the crack, and count") : In.Rope < 0 ? Say23("Take a rope: the drop, and seven metres for the edge") : Say23("");
	case Step::Anchor:
		if (In.Anchors == nullptr) { return Say23(""); }
		if (In.Anchors->IsGood()) { return Say23(""); }
		return In.Anchors->Tied() > In.Anchors->Proven() ? Say23("Lean back into it, hard, before you trust it") : Say23("Knock on what is there. Tie the rope to two things that hold");
	case Step::Open:
		if (In.Open > 0 && !In.bClipped) { return Say23("Clip in: you are standing on it", "Clip in: you are standing on it"); }
		return In.Open < Slabs ? Say23("Put the bar under a loose slab") : Say23("");
	case Step::Down:
		if (AtKnot(In)) { return Say23("Up again, and take a longer rope"); }
		if (!In.bOnRope && In.Depth < 1.0) { return !Reaches(In.Rope) && (Told & (1u << Short)) != 0u ? Say23("Take a longer rope") : Say23("Over the edge, and down"); }
		if (In.bFeet) { return Say23("Unclip with X", "Hold X to unclip"); }
		return !In.bWiped && In.Depth > BeamAt - 1.2 && In.Depth < BeamAt + 1.6 ? Say23("There is mud on the beam. Wipe it off") : Say23("");
	case Step::Below: return bCalled ? Say23("") : Say23(In.Through > 0 ? "Walk where the nails are" : "Look at the boards before you walk on them");
	case Step::Signs: return In.bRead[0] && In.bRead[1] && In.bRead[2] ? Say23("") : Say23(In.bLamp ? "Wipe the mud off the signs" : "Hang the lantern on the old street lamp");
	default: return Say23("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Morning, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Drops(Dt, In, Out);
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
}  // namespace TD::Mission::Under
