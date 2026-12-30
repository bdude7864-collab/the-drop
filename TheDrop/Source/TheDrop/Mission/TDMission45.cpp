// THE DROP - mission 4.5 "The Way Back Up", see the header.
#include "TDMission45.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Up45
{
namespace
{
const char* const Names45[] = {"wait", "falls", "free", "bolt", "sill", "chapel", "yard", "steps", "row", "end", "call", "hook", "over", "light", "done"};
enum Once45
{
	Goes45 = 0, Counted45, Hiss45, Over45, Prints45, Still45, Free45, Turns45, Mended45, Passed45, Shut45, Front45, Sat45, Names45_, Chord45, Out45, Rail45, Top45, Dim45, Lit45, Stone45, Ends45, Lamp45, Echo45, Answer45,
	Hers45, His45, Edge45, Holds45, Leave45,
	Hang45, Swept45                                                  // may come at any time, or not at all
};
}  // namespace

const char* StepName(Step S) { return Names45[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names45[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

Place PlaceOf(Step S) { return S < Step::Chapel ? Place::Floor : S < Step::End ? Place::Street : Place::Rim; }

bool Mission::Once(int Bit)
{
	if (Has(Bit)) { return false; }
	Told |= 1ull << Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }

// For half a minute it is a film that one can see the footprints through; after a minute it is at his shins, after two at his chest.
double Mission::Floor() const
{
	const double S = std::max(0.0, SinceFalls - 9.0);
	return SinceFalls < 0.0 ? 0.0 : std::min(1.15, 0.0016 * S + 0.000078 * S * S);
}

double Mission::GetFear() const
{
	switch (Now)
	{
	case Step::Wait: return 0.10;
	case Step::Falls: return std::min(0.85, 0.35 + 0.45 * Floor());
	case Step::Free: return 0.5;
	case Step::Bolt: return Has(Mended45) ? (How == WayUp::Bolt::Risk ? 0.9 : 0.3) : 0.6;
	case Step::Sill: return 0.2;
	case Step::Chapel: return Has(Chord45) ? 0.5 : 0.05;
	case Step::Yard: return 0.5;
	case Step::Steps: return 0.7;
	case Step::Row: return Has(Dim45) && !Has(Lit45) ? 0.85 : 0.6;
	case Step::End: return 0.5;
	case Step::Call: return 0.6;
	case Step::Hook: return 0.3;
	case Step::Over: return 0.25;
	case Step::Light: case Step::Done: return 0.0;
	}
	return 0.0;
}

void Mission::Enter(Step Next, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	using WayUp::Leg;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto Do = [&Out](K Kind, const std::string& Text = "", int Count = 0) { Cue C; C.Kind = Kind; C.Text = Text; C.Count = Count; Out.push_back(C); };
	(void)In;
	switch (Next)
	{
	case Step::Wait:
		Way.Goes(Leg::ToFloor);
		Do(K::Card, Way.Card());
		Tell({{5.4, K::There, "M45_Lena_Two", Step::Wait}, {0.6, K::Say, "M45_Eli_What", Step::Wait}, {0.5, K::There, "M45_Lena_Free", Step::Wait}, {0.8, K::Goes, "", Step::Wait}, {7.0, K::Radio, "M45_Theo_Doing", Step::Falls},
			{0.7, K::Say, "M45_Eli_Standing", Step::Falls}, {0.6, K::Radio, "M45_Theo_Hardest", Step::Falls}, {2.6, K::Radio, "M45_Theo_Rope", Step::Falls}, {0.8, K::Say, "M45_Eli_Nods", Step::Falls}, {0.5, K::Radio, "M45_Theo_Good", Step::Falls}});
		break;
	case Step::Falls:
		SinceFalls = 0.0;
		Do(K::Water);
		Tell({{1.4, K::Say, "M45_Eli_Train", Step::Falls}, {0.8, K::Radio, "M45_Theo_Hear", Step::Falls}, {1.6, K::Say, "M45_Eli_Over", Step::Falls}, {0.7, K::Radio, "M45_Theo_Side", Step::Falls}, {0.6, K::Say, "M45_Eli_Other", Step::Falls},
			{0.6, K::Radio, "M45_Theo_Wet", Step::Falls}});
		break;
	case Step::Free: Do(K::Still); Tell({{4.2, K::Far, "M45_Lena_RopeFree", Step::Free}, {0.4, K::Climb, "", Step::Free}}); break;
	case Step::Bolt:
		Way.Goes(Leg::Pitch);
		Do(K::Cut, Way.Card());
		Tell({{5.0, K::Far, "M45_Lena_Lean", Step::Bolt}, {0.7, K::Say, "M45_Eli_Mine", Step::Bolt}, {0.6, K::Far, "M45_Lena_Seven", Step::Bolt}, {0.4, K::Turns, "", Step::Bolt}});
		break;
	case Step::Sill:
		Tell({{1.2, K::There, "M45_Lena_Late", Step::Sill}, {0.7, K::Say, "M45_Eli_Late", Step::Sill}, {1.4, K::Radio, "M45_Moss_Back", Step::Sill}, {0.8, K::There, "M45_Lena_How", Step::Sill}, {0.5, K::Radio, "M45_Moss_River", Step::Sill},
			{1.2, K::Radio, "M45_Ruiz_Front", Step::Sill}, {0.9, K::There, "M45_Lena_Front", Step::Sill}, {0.7, K::Say, "M45_Eli_Front", Step::Sill}, {1.4, K::Next, "", Step::Sill}});
		break;
	case Step::Chapel:
		Way.Stops();
		Way.Goes(Leg::ToStreet);
		Do(K::Card, Way.Card());
		Tell({{5.6, K::There, "M45_Lena_Ten", Step::Chapel}});
		if (Way.Has().bStove) { Tell({{1.6, K::Say, "M45_Eli_Tea", Step::Chapel}, {0.7, K::There, "M45_Lena_Tea", Step::Chapel}}); }
		else if (Way.Has().bFood) { Tell({{1.6, K::Say, "M45_Eli_Flapjack", Step::Chapel}, {0.7, K::There, "M45_Lena_Flapjack", Step::Chapel}}); }
		Tell({{2.8, K::There, "M45_Lena_Eli", Step::Chapel}, {0.8, K::Say, "M45_Eli_Know", Step::Chapel}, {0.8, K::There, "M45_Lena_Not", Step::Chapel}, {3.4, K::Chord, "", Step::Chapel}, {2.6, K::Say, "M45_Eli_Who", Step::Chapel},
			{0.8, K::There, "M45_Lena_Bellows", Step::Chapel}, {0.2, K::Rises, "", Step::Chapel}, {0.6, K::There, "M45_Lena_Go", Step::Chapel}});
		break;
	case Step::Yard: Tell({{0.8, K::There, "M45_Lena_Rail", Step::Yard}, {0.6, K::Say, "M45_Eli_Loose", Step::Yard}, {0.5, K::There, "M45_Lena_Which", Step::Yard}, {0.5, K::Say, "M45_Eli_Tell", Step::Yard}}); break;
	case Step::Steps: break;
	case Step::Row: Tell({{1.0, K::There, "M45_Lena_Houses", Step::Row}}); break;
	case Step::End:
		Way.Goes(Leg::ToRope);
		Way.Hurt();
		Do(K::Card, Way.Card());
		Tell({{6.4, K::Say, "M45_Eli_NoRope", Step::End}, {0.7, K::There, "M45_Lena_Was", Step::End}, {1.8, K::Say, "M45_Eli_Light", Step::End}, {0.3, K::Lamp, "", Step::End}, {0.7, K::There, "M45_Lena_Lamp", Step::End}, {0.6, K::Say, "M45_Eli_Moss", Step::End}});
		break;
	case Step::Call: break;
	case Step::Hook:
		Tell({{0.8, K::Far, "M45_Ruiz_Many", Step::Hook}, {0.5, K::Say, "M45_Eli_Two", Step::Hook}, {1.0, K::Far, "M45_Ruiz_One", Step::Hook}, {0.6, K::There, "M45_Lena_Talk", Step::Hook}, {0.8, K::Hook, "", Step::Hook}});
		break;
	case Step::Over: Way.Goes(Leg::Rope); Do(K::Hoist); break;
	case Step::Light:
		Do(K::Holds, Way.Has().bCore ? "Core" : Way.Has().bSlate ? "Slate" : "Card");
		Tell({{5.0, K::There, Way.Has().bCore ? "M45_Lena_Core" : Way.Has().bSlate ? "M45_Lena_Slate" : "M45_Lena_Card", Step::Light}, {3.0, K::There, "M45_Moss_Time", Step::Light}, {0.8, K::Say, "M45_Eli_Time", Step::Light},
			{1.8, K::There, "M45_Theo_Kettle", Step::Light}, {2.2, K::There, "M45_Moss_Off", Step::Light}});
		break;
	case Step::Done: Do(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Counted45 + 1, Prints45 + 1, Free45 + 1, Passed45 + 1, Front45 + 1, Out45 + 1, Rail45 + 1, Top45 + 1, Stone45 + 1, Lamp45 + 1, Answer45 + 1, His45 + 1, Edge45 + 1, Leave45 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Called = Sweeps = 0;
	SinceFalls = Next == Step::Free ? 80.0 : Next > Step::Free ? 400.0 : -1.0;
	// the clock has gone on until then
	const WayUp::Bag Was = Way.Has();
	Way = WayUp::Clock(Was);
	if (Next > Step::Wait) { Way.Goes(WayUp::Leg::ToFloor); }
	if (Next > Step::Bolt) { Way.Goes(WayUp::Leg::Pitch); }
	if (Next > Step::Chapel) { Way.Stops(); Way.Goes(WayUp::Leg::ToStreet); }
	if (Next > Step::End) { Way.Goes(WayUp::Leg::ToRope); Way.Hurt(); }
	if (Next > Step::Over) { Way.Goes(WayUp::Leg::Rope); }
	Enter(Next, Input(), Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Wait: return Has(Counted45);
	case Step::Falls: return Has(Prints45) && bSilent && SinceFalls > T.SheNeeds * 0.84;
	case Step::Free: return Has(Free45) && In.Up > 2.6;
	case Step::Bolt: return Has(Passed45) && Beats.empty();
	case Step::Sill: return Has(Front45);
	case Step::Chapel: return Has(Out45);
	case Step::Yard: return In.bAtSteps;
	case Step::Steps: return In.bAtTop;
	case Step::Row: return Has(Stone45) && bSilent;
	case Step::End: return Has(Lamp45) && bSilent;
	case Step::Call: return Has(Answer45) && bSilent;
	case Step::Hook: return Has(His45);
	case Step::Over: return In.Hoisted >= 1.0;
	case Step::Light: return Has(Leave45) && bSilent && Quiet > 3.2;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(double Dt, const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	if (SinceFalls >= 0.0) { SinceFalls += Dt; }
	if (In.bSwept && ++Sweeps == 1) { Once(Swept45); Tell({{1.2, K::There, "M45_Lena_Hold", Step::Row}}); }
	switch (Now)
	{
	case Step::Wait:
		if (Clock > 9.0) { Once(Goes45); }
		if (bSilent && Clock > 12.0) { Once(Goes45); Once(Counted45); }
		break;
	case Step::Falls:
		Once(Hiss45);
		if (bSilent && Clock > 8.0) { Once(Over45); }
		if (Has(Over45) && Floor() > 0.06 && Beats.empty() && Once(Prints45)) { Tell({{0.0, K::Say, "M45_Eli_Prints", Step::Falls}, {0.7, K::Radio, "M45_Theo_Whose", Step::Falls}, {0.9, K::Say, "M45_Eli_Yours", Step::Falls}}); }
		if (In.bHangs) { Once(Hang45); }
		break;
	case Step::Free: if (bSilent && Clock > 5.0) { Once(Still45); Once(Free45); } break;
	case Step::Bolt:
		if (Beats.empty() && Clock > 6.0) { Once(Turns45); }
		if (Has(Turns45) && !Has(Mended45) && In.Mend >= 0)
		{
			Once(Mended45);
			How = In.Mend == 0 ? WayUp::Bolt::New : In.Mend == 1 ? WayUp::Bolt::Sling : WayUp::Bolt::Risk;
			Way.Mends(How);
			if (How == WayUp::Bolt::New) { Tell({{0.6, K::Say, "M45_Eli_New", Step::Bolt}}); }
			else if (How == WayUp::Bolt::Sling) { Tell({{0.6, K::Say, "M45_Eli_Sling", Step::Bolt}}); }
		}
		if (Has(Mended45) && In.bOverSill && Once(Passed45)) { if (How == WayUp::Bolt::Risk) { Tell({{0.0, K::Comes, "", Step::Bolt}, {1.8, K::Say, "M45_Eli_Gone", Step::Sill}, {0.6, K::There, "M45_Lena_Gone", Step::Sill}}); } }
		else if (Has(Turns45) && In.bOverSill && !Has(Mended45)) { Once(Mended45); Once(Passed45); How = WayUp::Bolt::Risk; Tell({{0.0, K::Comes, "", Step::Bolt}, {1.8, K::Say, "M45_Eli_Gone", Step::Sill}, {0.6, K::There, "M45_Lena_Gone", Step::Sill}}); }
		break;
	case Step::Sill: if (bSilent && Clock > 3.0) { Once(Shut45); Once(Front45); } break;
	case Step::Chapel:
		if (bSilent && Clock > 8.0) { Once(Sat45); Once(Names45_); Once(Chord45); }
		if (Has(Chord45) && In.bAtYard) { Once(Out45); }
		break;
	case Step::Yard: break;
	case Step::Steps: Once(Rail45); break;
	case Step::Row:
		Once(Top45);
		if (In.Along > 0.40 && Beats.empty() && Once(Dim45))
		{
			Tell({{0.0, K::Dim, "", Step::Row}});
			if (Way.Has().bBatteries) { Tell({{1.6, K::Say, "M45_Eli_Batteries", Step::Row}, {2.4, K::Bright, "", Step::Row}}); }
			else { Tell({{1.2, K::Say, "M45_Eli_Dark", Step::Row}, {0.6, K::There, "M45_Lena_Behind", Step::Row}}); }
		}
		if (Has(Dim45) && Beats.empty()) { Once(Lit45); }
		if (In.bAtRope && Has(Dim45) && Once(Stone45))
		{
			Once(Lit45);
			Tell({{0.9, K::Stone, "", Step::Row}, {1.0, K::Say, "M45_Eli_Hand", Step::Row}, {0.6, K::There, "M45_Lena_Another", Step::Row}, {0.8, K::There, Way.Has().bAid ? "M45_Lena_Aid" : "M45_Lena_Sock", Step::Row}, {1.4, K::Next, "", Step::Row}});
		}
		else if (In.bAtRope && !Has(Dim45)) { Once(Dim45); Once(Lit45); }
		break;
	case Step::End: if (bSilent && Clock > 8.0) { Once(Ends45); Once(Lamp45); } break;
	case Step::Call:
		if (In.Calls > 0 && !Has(Answer45))
		{
			++Called;
			Once(Echo45);
			if (Called < 3) { Tell({{0.0, K::Echo, "", Step::Call, Called}}); }
			else { Once(Answer45); Tell({{0.0, K::Echo, "", Step::Call, Called}, {3.4, K::Answer, "", Step::Call}, {0.0, K::Far, "M45_Ruiz_Again", Step::Call}}); }
		}
		break;
	case Step::Hook:
		if (In.bHookHers) { Once(Hers45); }
		if (In.bHookHers && In.bHookHis) { Once(His45); }
		break;
	case Step::Over: Once(Edge45); break;
	case Step::Light:
		Once(Holds45);
		if (bSilent && Clock > 16.0 && (In.bLooksBack || Clock > 32.0) && Once(Leave45)) { Tell({{0.6, K::Say, "M45_Eli_Leave", Step::Light}}); }
		break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	while (!Beats.empty() && (Beats.front().Kind == CueKind::Comes || (!In.bSpoken && Quiet >= Beats.front().Wait)))
	{
		Cue C;
		C.Kind = Beats.front().Kind;
		C.Text = Beats.front().Text;
		C.Count = Beats.front().Count;
		Beats.erase(Beats.begin());
		const bool bWords = C.Kind == CueKind::Say || C.Kind == CueKind::There || C.Kind == CueKind::Radio || C.Kind == CueKind::Far;
		Quiet = 0.0;
		Out.push_back(C);
		if (bWords || Beats.empty() || Beats.front().Wait > 0.0) { break; }
	}
}

std::string Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Falls: return !Has(Prints45) || In.bHangs ? "" : "{clip} You can hang yourself on the rope. Don't climb: she's on it";
	case Step::Free: return !Has(Free45) ? "" : In.bHangs ? "{climb} Up" : "{clip} On to the rope, and up";
	case Step::Bolt:
		if (!Has(Turns45) || Has(Passed45)) { return ""; }
		if (Has(Mended45)) { return In.bAtKnot ? "{rig} Past the bolt" : In.bAtLip ? "{rig} Over the sill" : "{climb} Up"; }
		return Way.Has().bDrill ? "The bolt turns. {use} puts a new one in beside it. {rig} goes past it as it is" : "The bolt turns. {use} hangs the rope round the pillar with a sling. {rig} goes past it as it is";
	case Step::Chapel: return Has(Chord45) ? "Out. Across the yard, to the steps" : "";
	case Step::Yard: return "The steps";
	case Step::Steps: return In.bAtBeam ? "{crouch} Under the timber" : "Up. When it comes: hold {use} on the rail until it has gone by";
	case Step::Row: return In.bOut ? "It's deeper out here. Keep to the houses" : Clock > 30.0 && !In.bAtRope ? "Along the houses, to the rope" : "";
	case Step::Call: return Called == 0 ? "{call} Call out" : Has(Answer45) ? "" : "{call} Again";
	case Step::Hook: return !Beats.empty() ? "" : !In.bHookHers ? "{use} Her first" : !In.bHookHis ? "{use} And yourself" : "";
	case Step::Light: return Beats.empty() && Clock > 20.0 && !Has(Leave45) ? "Look back" : "";
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Wait, In, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(Dt, In);
	while (Now != Step::Done && IsDone(In)) { Enter(static_cast<Step>(static_cast<int>(Now) + 1), In, Out); }
	if (Now == Step::Done || In.bBusy || In.bSpoken || (!Beats.empty() && Now != Step::Falls && Now != Step::Yard && Now != Step::Row && Now != Step::Bolt)) { return Out; }
	const std::string Want = Help(In);
	if (Want != HelpFor)
	{
		HelpFor = Want;
		HelpIn = (std::min)(HelpIn, T.StartDelay);
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !Want.empty())
	{
		HelpIn = T.RemindEvery;
		Cue C;
		C.Text = Want;
		Out.push_back(C);
	}
	return Out;
}
}  // namespace TD::Mission::Up45
