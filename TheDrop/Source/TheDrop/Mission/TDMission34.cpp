// THE DROP - mission 3.4 "The Cathedral", see the header.
#include "TDMission34.h"

#include <algorithm>

namespace TD::Mission::Cathedral
{
namespace
{
const char* const Names34[] = {"camp", "window", "light", "ropes", "sill", "void", "knot", "floor", "camp4", "room", "done"};
enum Once34
{
	Candle34, Tag34, Out34, Shout34, Missed34, Counted34, Up34, Across34, Down34, Tied34, Bolts34, Turns34, Other34, Under34, Free34, Turning34, Drop34, See34, Near34, Off34, Past34, White34, Feet34, Rope34,
	One34, Three34, Shown34, End34
};

Cue Help34(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only34(CueKind Kind)
{
	Cue C;
	C.Kind = Kind;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names34[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names34[I]) { return static_cast<Step>(I); }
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
	case Step::Camp: Tell({{2.4, K::Hers, "M34_Lena_Here", Step::Camp}}); break;
	case Step::Window: Beats.clear(); break;
	case Step::Light: Tell({{1.4, K::Radio, "M34_Moss_Ready", Step::Light}}); break;
	case Step::Ropes: Tell({{1.0, K::Say, "M34_Eli_Ropes", Step::Ropes}, {0.7, K::Hers, "M34_Lena_Ropes", Step::Ropes}}); break;
	case Step::Sill: Tell({{0.8, K::Radio, "M34_Theo_Under", Step::Sill}, {0.7, K::Say, "M34_Eli_Under", Step::Sill}, {0.8, K::Radio, "M34_Theo_Last", Step::Sill}}); break;
	case Step::Void: Beats.clear(); Tell({{1.2, K::Say, "M34_Eli_Free", Step::Void}}); break;
	case Step::Knot: break;
	case Step::Floor: break;
	case Step::Camp4: Beats.clear(); Out.push_back(Only34(K::OthersCome)); Tell({{2.0, K::Hers, "M34_Lena_Camp", Step::Camp4}}); break;
	case Step::Room: Beats.clear(); Tell({{1.2, K::Radio, "M34_Moss_Lot", Step::Room}, {0.8, K::Say, "M34_Eli_Lot", Step::Room}, {1.0, K::Radio, "M34_Moss_Lights", Step::Room}, {0.6, K::Lights, "", Step::Room}}); break;
	case Step::Done: Out.push_back(Only34(K::Done)); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Out34, Up34, Tied34, Free34, Free34, Near34, White34, One34, Shown34, End34};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Camp: return Clock > 6.0 && bSilent && In.bOut;
	case Step::Window: return Has(Counted34) && bSilent;
	case Step::Light: return Has(Up34) && Has(Across34) && Has(Down34) && In.bDroneBack && bSilent;
	case Step::Ropes: return In.bTied && In.bAnchor && Has(Other34) && bSilent;
	case Step::Sill: return In.bRebelay && In.Depth > 16.0;
	case Step::Void: return In.Depth >= KnotStarts;
	case Step::Knot: return In.bPast && Has(Past34) && bSilent;
	case Step::Floor: return In.bFree && Has(Feet34) && Has(Rope34) && bSilent && Quiet > 1.5;
	case Step::Camp4: return In.Lamps >= LampCount && Has(Three34) && bSilent && Quiet > 1.0;
	case Step::Room: return Has(End34) && bSilent && Quiet > 3.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	(void)Out;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Camp:
		if (In.bCandle && Once(Candle34)) { Tell({{0.4, K::Say, "M34_Eli_Candle", Step::Camp}, {0.8, K::Hers, "M34_Lena_Candle", Step::Camp}}); }
		if (In.bTag && Once(Tag34)) { Tell({{0.4, K::Say, "M34_Priya_Tag", Step::Camp}, {1.0, K::Hers, "M34_Lena_Tag", Step::Camp}}); }
		break;
	case Step::Window:
		if (In.bOut && Once(Out34))
		{
			Tell({{0.2, K::Say, "M34_Eli_Head", Step::Window}, {2.6, K::Say, "M34_Priya_Lamp", Step::Window}, {0.6, K::Say, "M34_Eli_On", Step::Window}, {0.9, K::Say, "M34_Priya_No", Step::Window},
				{0.6, K::Say, "M34_Eli_Nothing", Step::Window}, {1.2, K::Hers, "M34_Lena_Told", Step::Window}, {1.4, K::Say, "M34_Priya_Shout", Step::Window}, {0.5, K::Say, "M34_Eli_What", Step::Window},
				{0.4, K::Say, "M34_Priya_Any", Step::Window}});
		}
		if (In.bMissed && !In.bCounted && bSilent && Once(Missed34)) { Tell({{0.5, K::Say, "M34_Eli_Again", Step::Window}}); }
		if (In.bCounted && In.Shouts > 0 && Once(Counted34))
		{
			Tell({{0.5, K::Say, "M34_Eli_Came", Step::Window}, {0.8, K::Say, "M34_Eli_Seconds", Step::Window}, {0.8, K::Say, "M34_Priya_Sum", Step::Window}, {1.4, K::Say, "M34_Eli_Sum", Step::Window},
				{1.0, K::Say, "M34_Priya_Weather", Step::Window}});
		}
		break;
	case Step::Light:
		if (In.Sent == 0 && Once(Up34)) { Tell({{0.2, K::DroneUp, "", Step::Light}, {0.4, K::Radio, "M34_Moss_Up", Step::Light}, {1.4, K::Say, "M34_Eli_Star", Step::Light}, {0.8, K::Radio, "M34_Moss_Ninety", Step::Light}}); }
		if (In.Sent == 1 && Once(Across34)) { Tell({{0.2, K::DroneAcross, "", Step::Light}, {1.6, K::Radio, "M34_Moss_Across", Step::Light}}); }
		if (In.Sent == 2 && Once(Down34))
		{
			Tell({{0.2, K::DroneDown, "", Step::Light}, {0.6, K::Radio, "M34_Moss_Down", Step::Light}, {1.0, K::Radio, "M34_Moss_White", Step::Light}, {1.0, K::Radio, "M34_Moss_Line", Step::Light},
				{0.5, K::Hers, "M34_Lena_Line", Step::Light}, {0.9, K::Say, "M34_Priya_Later", Step::Light}});
		}
		break;
	case Step::Ropes:
		if (In.bTied && Once(Tied34)) { Tell({{0.4, K::Say, "M34_Eli_Tied", Step::Ropes}, {1.6, K::Hers, "M34_Lena_Looks", Step::Ropes}, {0.6, K::Say, "M34_Eli_Hm", Step::Ropes}, {0.8, K::Hers, "M34_Lena_Good", Step::Ropes}}); }
		if (In.bTied && bSilent && Once(Bolts34)) { Tell({{1.4, K::Say, "M34_Eli_Bolts", Step::Ropes}, {0.6, K::Hers, "M34_Lena_Bolts", Step::Ropes}}); }
		if ((In.Knocked & 1) != 0 && Once(Turns34)) { Tell({{0.4, K::Say, "M34_Eli_Turns", Step::Ropes}}); }
		if ((In.Knocked & 1) != 0 && Has(Turns34) && Once(Other34)) { Tell({{0.6, K::Hers, "M34_Lena_Other", Step::Ropes}}); }
		else if (In.bAnchor && !Has(Other34) && bSilent) { (void)Once(Other34); }
		break;
	case Step::Sill: break;
	case Step::Void:
		if (In.Depth > 26.0 && Once(Turning34)) { Tell({{0.5, K::Say, "M34_Eli_Turning", Step::Void}, {0.6, K::Say, "M34_Priya_Which", Step::Void}, {1.4, K::Say, "M34_Eli_Way", Step::Void}}); }
		if (In.Depth > 58.0 && Once(Drop34)) { Tell({{0.3, K::Say, "M34_Eli_Drop", Step::Void}, {4.2, K::Say, "M34_Eli_Landed", Step::Void}}); }
		if (In.Depth > 69.0 && Once(See34)) { Tell({{0.8, K::Radio, "M34_Moss_See", Step::Void}}); }
		break;
	case Step::Knot:
		if (In.bNearKnot && Once(Near34)) { Tell({{0.3, K::Say, "M34_Eli_Knot", Step::Knot}, {0.6, K::Radio, "M34_Theo_Hand", Step::Knot}, {1.0, K::Radio, "M34_Theo_Above", Step::Knot}}); }
		if (In.bDescenderOff && Once(Off34))
		{
			Beats.clear();
			Tell({{0.8, K::Say, "M34_Eli_Off", Step::Knot}, {0.5, K::Radio, "M34_Theo_Dont", Step::Knot}, {0.9, K::Say, "M34_Eli_Look", Step::Knot}});
		}
		if (In.bPast && Once(Past34)) { Tell({{0.8, K::Say, "M34_Eli_Past", Step::Floor}, {0.9, K::Radio, "M34_Theo_Breathe", Step::Floor}}); }
		break;
	case Step::Floor:
		if (In.Depth > 118.0 && Once(White34)) { Tell({{0.4, K::Say, "M34_Eli_Floor", Step::Floor}}); }
		if (In.bFeet && Once(Feet34))
		{
			Tell({{1.6, K::Say, "M34_Eli_Down", Step::Floor}, {0.7, K::Radio, "M34_Priya_Gypsum", Step::Floor}, {2.4, K::Say, "M34_Eli_Steps", Step::Floor}, {1.2, K::Radio, "M34_Lena_Steps", Step::Floor},
				{1.6, K::Radio, "M34_Priya_Come", Step::Floor}});
		}
		if (In.bFree && Has(Feet34) && bSilent && Once(Rope34)) { Tell({{0.6, K::Say, "M34_Eli_RopeFree", Step::Floor}}); }
		break;
	case Step::Camp4:
		if (In.Lamps >= 1 && Once(One34)) { Tell({{0.4, K::Say, "M34_Eli_One", Step::Camp4}}); }
		if (In.Lamps >= LampCount && Once(Three34)) { Tell({{0.6, K::Say, "M34_Eli_Three", Step::Camp4}}); }
		break;
	case Step::Room:
		if (Has(Shown34) && !Has(End34) && In.bShown)
		{
			(void)Once(End34);
			Tell({{0.3, K::Dark, "", Step::Room}, {0.8, K::Radio, "M34_Moss_Out", Step::Room}, {1.6, K::Say, "M34_Priya_Dark", Step::Room}, {1.0, K::Say, "M34_Eli_Dark", Step::Room}, {0.7, K::Say, "M34_Priya_Know", Step::Room}});
		}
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
	if (C.Kind == CueKind::Lights && Once(Shown34))
	{
		using K = CueKind;
		Tell({{1.6, K::Say, "M34_Priya_Oh", Step::Room}, {1.8, K::Hers, "M34_Lena_Oh", Step::Room}, {1.0, K::Say, "M34_Eli_Ceiling", Step::Room}, {0.6, K::Radio, "M34_Moss_Ceiling", Step::Room},
			{0.6, K::Radio, "M34_Theo_Tell", Step::Room}, {0.8, K::Say, "M34_Eli_Tell", Step::Room}, {1.2, K::Radio, "M34_Theo_Name", Step::Room}});
	}
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Camp: return Help34("To the hole in the wall, and your head out of it");
	case Step::Window: return Help34(In.Shouts == 0 ? "Call out: [H]. Then press it again when it comes back" : "Once more: call, and press again when it comes back", In.Shouts == 0 ? "Call out: left on the pad, held. Again when it comes back" : "Once more: call, and again when it comes back");
	case Step::Light: return Help34(In.bDroneBack ? "Look where she is to go, and tell Moss" : "");
	case Step::Ropes: return Help34(!In.bTied ? "Tie the two ropes to each other" : In.Knocked == 0 ? "Knock on her bolts" : !In.bAnchor ? "The rope onto the one that holds" : "");
	case Step::Sill: return Help34(!In.bOnRope ? "Onto the rope, and over the sill" : !In.bRebelay ? "A rebelay on the last bit of rock" : "Down");
	case Step::Void: return Help34("Down");
	case Step::Knot: return Help34(In.bJammed ? "Up a little: change over, climb, change back" : !In.bNearKnot ? "Down to the knot, and stop a hand above it" : !In.bPast ? "Past the knot: [B]" : "", In.bJammed || !In.bNearKnot || In.bPast ? "" : "Past the knot: right shoulder");
	case Step::Floor: return Help34(!In.bFeet ? "Down" : !In.bFree ? "Off the rope" : "");
	case Step::Camp4: return Help34(In.Lamps < LampCount ? "Three lamps on their poles" : "");
	default: return Help34("");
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
}  // namespace TD::Mission::Cathedral
