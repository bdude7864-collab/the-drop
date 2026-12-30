// THE DROP - mission 3.6 "Theo's Line", see the header.
#include "TDMission36.h"

#include <algorithm>

namespace TD::Mission::Line36
{
namespace
{
const char* const Names36[] = {"meet", "check", "over", "knot", "floor", "bolt", "rig", "slack", "haul", "pass", "half", "sill", "sat", "done"};
enum Once36
{
	Down36, Legs36, Waist36, Chest36, Helmet36, Ring36, All36, Hums36, Rebelay36, Free36, Mum36, Stopped36, Answer36, Past36, Sums36, Swing36, Wrong36, Sat1, Sat2, Longer36, Hello36, Groans36, Felt36, Over36, Under36, Got36
};
constexpr double StillAtKnot = 3.0;

Cue Help36(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names36[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names36[I]) { return static_cast<Step>(I); }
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
	Clock = Quiet = BounceIn = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto At = [&Out](K Kind) { Cue C; C.Kind = Kind; Out.push_back(C); };
	switch (Next)
	{
	case Step::Meet: Tell({{2.0, K::Say, "M36_Eli_Who", Step::Meet}, {1.0, K::There, "M36_Ruiz_Van", Step::Meet}, {0.6, K::Sits, "", Step::Meet}}); break;
	case Step::Check: Tell({{0.8, K::There, "M36_Ruiz_Check", Step::Check}}); break;
	case Step::Over: At(K::Goes); Tell({{2.0, K::There, "M36_Ruiz_Hand", Step::Over}}); break;
	case Step::Knot: break;
	case Step::Floor:
		Tell({{2.5, K::Radio, "M36_Lena_Down", Step::Floor}, {1.4, K::Radio, "M36_Lena_Leg", Step::Floor}, {1.0, K::Radio, "M36_Theo_Leg", Step::Floor}, {1.8, K::Radio, "M36_Theo_Show", Step::Floor},
			{0.8, K::Radio, "M36_Moss_Show", Step::Floor}, {0.8, K::Room, "", Step::Floor}, {5.5, K::Radio, "M36_Theo_Room", Step::Floor}});
		break;
	case Step::Bolt: break;
	case Step::Rig: Tell({{0.8, K::Say, "M36_Eli_Edge", Step::Rig}}); break;
	case Step::Slack: Tell({{0.4, K::Say, "M36_Eli_Pull", Step::Slack}}); break;
	case Step::Haul: break;
	case Step::Pass: At(K::Later); Tell({{1.8, K::Say, "M36_Eli_KnotUp", Step::Pass}, {0.6, K::There, "M36_Ruiz_KnotUp", Step::Pass}}); break;
	case Step::Half:
		At(K::Later);
		Tell({{3.5, K::Radio, "M36_Theo_Half", Step::Half}, {0.6, K::Say, "M36_Eli_Half", Step::Half}, {1.8, K::Radio, "M36_Theo_Told", Step::Half}, {2.2, K::Radio, "M36_Theo_Told2", Step::Half}, {2.6, K::Radio, "M36_Theo_Told3", Step::Half},
			{2.6, K::Say, "M36_Eli_Told", Step::Half}, {1.0, K::Radio, "M36_Theo_Told4", Step::Half}, {2.4, K::Radio, "M36_Lena_Stop", Step::Half}, {0.6, K::Say, "M36_Eli_Legs2", Step::Half}, {2.6, K::Radio, "M36_Theo_Legs", Step::Half}});
		break;
	case Step::Sill: At(K::Later); Tell({{2.2, K::There, "M36_Ruiz_Lamp", Step::Sill}, {1.0, K::There, "M36_Ruiz_Quiet", Step::Sill}}); break;
	case Step::Sat:
		Tell({{2.5, K::There, "M36_Theo_In", Step::Sat}, {4.5, K::Say, "M36_Eli_Ceiling", Step::Sat}, {1.4, K::There, "M36_Theo_Ceiling", Step::Sat}, {1.8, K::There, "M36_Theo_Ceiling2", Step::Sat}, {4.0, K::Radio, "M36_Moss_Visitor", Step::Sat}});
		break;
	case Step::Done: At(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Legs36, Hums36, Answer36, Sums36, Swing36, Wrong36, Sat1, Groans36, Felt36, Under36, Under36, Got36 + 1, Got36 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	if (Next < Step::Over && Next > Step::Meet) { Cue C; C.Kind = CueKind::Sits; Out.push_back(C); }
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Meet: return Has(Down36) && bSilent;
	case Step::Check: return Has(All36) && bSilent;
	case Step::Over: return In.bAtKnot && Has(Stopped36) && bSilent && In.Still > StillAtKnot + 2.0;
	case Step::Knot: return In.bOnFloor && Has(Answer36) && Has(Past36) && bSilent;
	case Step::Floor: return Has(Sums36) && bSilent;
	case Step::Bolt: return In.bOut && In.bBack && Has(Swing36) && bSilent;
	case Step::Rig: return In.bBag && In.bClamp && In.bPulleys && bSilent;
	case Step::Slack: return In.bOff && Has(Hello36) && bSilent;
	case Step::Haul: return In.Hauled >= HaulFor && bSilent;
	case Step::Pass: return In.Passed >= PassSteps && Has(Over36) && bSilent && Quiet > 1.5;
	case Step::Half: return In.Hauled >= HalfFor && bSilent && Quiet > 1.0;
	case Step::Sill: return In.bIn && bSilent;
	case Step::Sat: return bSilent && Clock > 6.0 && Quiet > 3.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In)
{
	using K = CueKind;
	using TD::Feel::Does;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Meet:
		if (In.bSits && bSilent && Once(Down36))
		{
			Tell({{1.4, K::There, "M36_Theo_Hundred", Step::Meet}, {1.2, K::Say, "M36_Eli_Weeks", Step::Meet}, {0.6, K::There, "M36_Theo_Weeks", Step::Meet}, {0.8, K::Say, "M36_Eli_How", Step::Meet}, {1.4, K::There, "M36_Theo_Long", Step::Meet},
				{2.4, K::There, "M36_Theo_See", Step::Meet}, {2.0, K::There, "M36_Theo_Black", Step::Meet}, {0.8, K::Say, "M36_Eli_Nobody", Step::Meet}, {1.6, K::There, "M36_Theo_Named", Step::Meet}, {1.0, K::Say, "M36_Eli_Up", Step::Meet},
				{0.8, K::There, "M36_Theo_Up", Step::Meet}});
		}
		break;
	case Step::Check:
		if (In.bSeen[0] && Once(Legs36)) { Tell({{0.3, K::Say, "M36_Eli_Legs", Step::Check}}); }
		if (In.bSeen[1] && Once(Waist36)) { Tell({{0.3, K::Say, "M36_Eli_Waist", Step::Check}}); }
		if (In.bSeen[2] && Once(Chest36)) { Tell({{0.3, K::Say, "M36_Eli_Chest", Step::Check}, {0.5, K::There, "M36_Theo_Chest", Step::Check}}); }
		if (In.bSeen[3] && Once(Helmet36)) { Tell({{0.3, K::Say, "M36_Eli_Helmet", Step::Check}}); }
		if (In.bSeen[4] && Once(Ring36))
		{
			// nobody hurries with this
			Tell({{1.6, K::Say, "M36_Eli_Gate", Step::Check}, {1.6, K::Say, "M36_Eli_Gate2", Step::Check}, {2.4, K::There, "M36_Theo_Gate", Step::Check}, {2.2, K::There, "M36_Theo_Gate2", Step::Check}});
		}
		if (Has(Legs36) && Has(Waist36) && Has(Chest36) && Has(Helmet36) && Has(Ring36) && bSilent && Beats.empty() && Once(All36)) { Tell({{1.6, K::Say, "M36_Eli_Ready", Step::Check}, {1.0, K::There, "M36_Theo_Ready", Step::Check}}); }
		break;
	case Step::Over:
		if (In.bFelt && In.Does == Does::Slides && Once(Hums36)) { Tell({{0.2, K::Say, "M36_Eli_Hums", Step::Over}, {0.4, K::There, "M36_Ruiz_Hums", Step::Over}}); }
		if (In.Down > TD::Feel::RebelayAt - 0.5 && Once(Rebelay36)) { Tell({{0.6, K::Radio, "M36_Theo_Rebelay", Step::Over}, {0.5, K::Say, "M36_Eli_Rebelay", Step::Over}}); }
		if (In.Down > 24.0 && Once(Free36)) { Tell({{0.6, K::Radio, "M36_Theo_Free", Step::Over}}); }
		if (In.Down > 46.0 && Once(Mum36)) { Tell({{0.6, K::Radio, "M36_Theo_Mum", Step::Over}}); }
		if (In.bAtKnot && In.Still > StillAtKnot && Once(Stopped36)) { Tell({{0.2, K::Say, "M36_Eli_Stopped", Step::Over}, {0.7, K::There, "M36_Ruiz_Knot", Step::Over}}); }
		break;
	case Step::Knot:
		if ((In.bCalled || Clock > 14.0) && Once(Answer36))
		{
			Tell({{0.6, K::Say, "M36_Eli_Theo", Step::Knot}, {2.6, K::Radio, "M36_Theo_Look", Step::Knot}, {0.6, K::Say, "M36_Eli_What", Step::Knot}, {2.2, K::Radio, "M36_Theo_Minute", Step::Knot}, {5.0, K::Say, "M36_Eli_Minutes", Step::Knot},
				{0.8, K::There, "M36_Ruiz_Minutes", Step::Knot}});
		}
		if (In.bPastKnot && Has(Answer36) && Once(Past36)) { Tell({{0.8, K::Radio, "M36_Theo_Past", Step::Knot}, {3.5, K::There, "M36_Ruiz_Fast", Step::Knot}}); }
		break;
	case Step::Floor:
		if (In.bLit && Once(Sums36))
		{
			Tell({{2.2, K::Radio, "M36_Theo_Do", Step::Floor}, {3.0, K::Say, "M36_Eli_Out", Step::Floor}, {0.8, K::There, "M36_Ruiz_Out", Step::Floor}, {1.6, K::Say, "M36_Eli_Weigh", Step::Floor}, {1.0, K::Radio, "M36_Theo_Weigh", Step::Floor},
				{0.8, K::Radio, "M36_Priya_Weigh", Step::Floor}, {1.2, K::Say, "M36_Eli_Sum", Step::Floor}, {1.0, K::There, "M36_Ruiz_Sum", Step::Floor}, {1.2, K::Say, "M36_Eli_Bolt", Step::Floor}});
		}
		break;
	case Step::Bolt:
		if (In.bOut && Once(Swing36)) { Tell({{0.8, K::Say, "M36_Eli_Swing", Step::Bolt}, {1.2, K::Radio, "M36_Theo_Swing", Step::Bolt}}); }
		break;
	case Step::Rig:
		if (In.Wrong > 0 && !In.bClamp && Once(Wrong36)) { Tell({{0.2, K::There, "M36_Ruiz_Wrong", Step::Rig}, {0.8, K::Say, "M36_Eli_Clamp", Step::Rig}}); }
		break;
	case Step::Slack:
		if (In.Taken > 1.2 && Once(Sat1)) { Tell({{0.2, K::Radio, "M36_Theo_Sat", Step::Slack}}); }
		if (In.Taken > 2.7 && Once(Sat2)) { Tell({{0.1, K::Say, "M36_Eli_Pull2", Step::Slack}, {0.6, K::Radio, "M36_Theo_Sat2", Step::Slack}}); }
		if (In.Taken > 4.0 && !In.bOff && Once(Longer36)) { Tell({{0.2, K::There, "M36_Ruiz_Stretch", Step::Slack}}); }
		if (In.bOff && Once(Hello36)) { Beats.clear(); Tell({{0.4, K::Radio, "M36_Theo_Hello", Step::Slack}, {0.8, K::Radio, "M36_Lena_Off", Step::Slack}}); }
		break;
	case Step::Haul:
	case Step::Sill:
		// how it feels at the other end. What Ruiz has to say about it she says once.
		if (In.Feels != TD::Yoyo::Feels::Calm && BounceIn <= 0.0 && bSilent)
		{
			const bool bShaken = In.Feels == TD::Yoyo::Feels::Shaken;
			BounceIn = bShaken ? 6.0 : 11.0;
			Tell({{0.0, K::Radio, bShaken ? "M36_Theo_Shake" : "M36_Theo_Bounce", Now}});
			if (Once(Groans36)) { Tell({{0.6, K::There, "M36_Ruiz_Bounce", Now}}); }
		}
		if (Now == Step::Sill && In.Hauled > SillFor - 0.8 && Once(Under36)) { Beats.clear(); Tell({{0.2, K::Radio, "M36_Theo_Under", Step::Sill}, {0.5, K::There, "M36_Ruiz_Under", Step::Sill}}); }
		if (Now == Step::Sill && In.Hauled >= SillFor && Has(Under36) && bSilent && Beats.empty() && Once(Got36)) { Tell({{0.2, K::There, "M36_Ruiz_Got", Step::Sill}, {0.2, K::In, "", Step::Sill}}); }
		break;
	case Step::Pass:
		if (In.Passed >= 2 && Once(Felt36)) { Tell({{0.3, K::Radio, "M36_Theo_KnotUp", Step::Pass}}); }
		if (In.Passed >= PassSteps && Once(Over36)) { Tell({{0.6, K::Say, "M36_Eli_KnotOver", Step::Pass}}); }
		break;
	case Step::Half:
	case Step::Sat:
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
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Check: return Help36(Has(All36) ? "" : "Check him: legs, waist, chest, helmet, and the ring at his waist");
	case Step::Over: return Help36(In.bHand ? "" : "A hand on the rope, and keep it there");
	case Step::Knot: return Help36(Has(Answer36) ? "" : "Call down: [H]", "Call down: hold D-pad left");
	case Step::Bolt:
		if (!In.bOut) { return Help36("Onto the rope: [R]. Down to the rebelay: hold [E]", "Onto the rope: hold (X). Down to the rebelay: LT"); }
		return Help36(In.bBack ? "" : "Back up into the window, and off the rope", "");
	case Step::Rig:
		if (!In.bBag) { return Help36("The rope bag under the rope, on the sill"); }
		if (!In.bClamp) { return Help36("First what holds him"); }
		return Help36(In.bPulleys ? "" : "The pulleys");
	case Step::Slack: return Help36("To the rope. Hold to pull, let go to reach further");
	case Step::Haul: return Help36(In.Feels != TD::Yoyo::Feels::Calm ? "Listen: pull when it is quiet" : "Pull");
	case Step::Pass:
		switch (In.Passed)
		{
		case 0: return Help36("The second clamp, under the knot");
		case 1: return Help36("Let him down on to it");
		case 2: return Help36("The pulley off, and on again behind the knot");
		case 3: return Help36("The first clamp off");
		default: return Help36("");
		}
	case Step::Half: return Help36(In.Hauled < HalfFor ? "Pull" : "");
	case Step::Sill: return Help36(In.Hauled < SillFor ? "Pull when it is quiet" : "");
	default: return Help36("");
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
	Clock += Dt;
	BounceIn = (std::max)(0.0, BounceIn - Dt);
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
}  // namespace TD::Mission::Line36
