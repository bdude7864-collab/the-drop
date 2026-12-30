// THE DROP - mission 2.5 "Bad Air", see the header.
#include "TDMission25.h"

#include <algorithm>

namespace TD::Mission::BadAir
{
namespace
{
const char* const Names25[] = {"knock", "door", "drift", "down", "fresh", "air", "cache", "back", "done"};
enum Once25 { High25, Low25, Bolt1, Bolt2, SheSees, FirstBreath, Pulls, Beeps, Stirs, WentOut, Draught, FanRuns, Lowest25, Line25, Box25, Winze25, Shut25, Did };

Cue Say25(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names25[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names25[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

bool Mission::Once(int Which)
{
	const unsigned long long Bit = 1ull << Which;
	if ((Told & Bit) != 0ull) { return false; }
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
	case Step::Knock: Tell({{2.0, K::Say, "M25_Eli_Again", Step::Knock}, {0.8, K::Say, "M25_Priya_Yard", Step::Knock}}); break;
	case Step::Door:
		Tell({{0.6, K::Say, "M25_Priya_Stopping", Step::Door}, {0.8, K::Say, "M25_Eli_Frame", Step::Door}, {0.8, K::Say, "M25_Priya_Glass", Step::Door}, {1.2, K::Radio, "M25_Joyce_Glass", Step::Door},
			{0.8, K::Say, Have.bMeter ? "M25_Priya_Meter" : "M25_Priya_NoMeter", Step::Door}});
		break;
	case Step::Drift: Tell({{1.4, K::Say, "M25_Priya_Drift", Step::Drift}}); break;
	case Step::Down: Tell({{0.4, K::Say, "M25_Eli_Priya", Step::Down}}); break;
	case Step::Fresh:
	{
		Cue C;
		C.Kind = K::SheWakes;
		Out.push_back(C);
		Tell({{4.5, K::Say, "M25_Priya_Shout", Step::Fresh}, {0.8, K::Say, "M25_Eli_Coat", Step::Fresh}, {1.6, K::Say, "M25_Priya_Smell", Step::Fresh}, {0.8, K::Say, "M25_Eli_Floor", Step::Fresh},
			{0.8, K::Say, "M25_Priya_Damp", Step::Fresh}, {1.8, K::Say, "M25_Priya_Rule", Step::Fresh}, {0.6, K::Say, "M25_Eli_Rule", Step::Fresh}});
		break;
	}
	case Step::Air: Tell({{0.8, K::Say, "M25_Priya_Fan", Step::Air}, {0.8, K::Say, "M25_Priya_Second", Step::Air}, {0.8, K::Say, "M25_Eli_Through", Step::Air}, {0.4, K::Say, "M25_Priya_Upright", Step::Air}}); break;
	case Step::Cache: break;
	case Step::Back:
		Tell({{1.2, K::Radio, "M25_Joyce_Rods", Step::Back}});
		if (Have.bRelay) { Tell({{0.8, K::Say, "M25_Priya_Question", Step::Back}}); }
		Tell({{1.0, K::Say, "M25_Priya_Behind", Step::Back}});
		break;
	case Step::Done: { Cue C; C.Kind = K::Done; Out.push_back(C); break; }
	default: break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	KnockIn = -1.0;
	Knocked = 0;
	Reading = 0.0;
	bFell = Next >= Step::Down;
	if (Next == Step::Down)
	{
		Cue C;
		C.Kind = CueKind::SheFalls;
		Out.push_back(C);
	}
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Knock: return In.bAtDoor;
	case Step::Door: return In.bDoor;
	case Step::Drift: return bFell;
	case Step::Down: return In.bSheIsUp && !In.bPulls;
	case Step::Fresh: return bSilent && Clock > 5.0;
	case Step::Air: return In.bLowest && bSilent;
	case Step::Cache: return In.bLine && In.bBox && In.bWinze && bSilent;
	case Step::Back: return Knocked >= Knocks && bSilent && Clock >= T.Look;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In)
{
	using K = CueKind;
	switch (Now)
	{
	case Step::Door:
		if (In.Read >= 1 && Once(High25)) { Tell({{0.5, K::Say, Have.bMeter ? "M25_Eli_High" : "M25_Eli_FlameHigh", Step::Door}}); }
		if (In.Read >= Readings && Once(Low25)) { Tell({{0.5, K::Say, Have.bMeter ? "M25_Eli_Low" : "M25_Eli_FlameLow", Step::Door}, {0.6, K::Say, Have.bMeter ? "M25_Priya_Low" : "M25_Priya_FlameLow", Step::Drift}}); }
		break;
	case Step::Drift:
		if (In.Looked >= 1 && Once(Bolt1)) { Tell({{0.6, K::Say, "M25_Eli_Steel", Step::Drift}, {0.8, K::Say, "M25_Priya_Carrick", Step::Drift}, {0.6, K::SheGoes, "", Step::Drift, 2.0}}); }
		if (In.Looked >= 2 && Once(Bolt2)) { Tell({{0.6, K::Say, "M25_Priya_Next", Step::Drift}, {0.2, K::SheGoes, "", Step::Drift, 3.0}}); }
		break;
	case Step::Down:
		if (In.bPulls && Once(Pulls)) { Tell({{1.5, K::Say, "M25_Eli_Pull", Step::Down}}); }
		if (In.Breaths >= 1 && Once(FirstBreath)) { Tell({{0.8, K::Say, "M25_Eli_Lying", Step::Down}}); }
		break;
	case Step::Air:
		if (Have.bMeter && In.AtChest > 0.07 && In.AtFace < 0.05 && Once(Beeps)) { Tell({{0.6, K::Say, "M25_Eli_Shouting", Step::Air}}); }
		if (In.bWayOut && Once(Draught)) { Tell({{0.8, K::Say, "M25_Eli_Draught", Step::Air}}); }
		if (In.bRuns && !In.bWayOut && Once(Stirs)) { Beats.clear(); Tell({{0.8, K::Say, "M25_Priya_Off", Step::Air}}); }
		if (In.bOneWentOut && Once(WentOut)) { Tell({{0.6, K::Say, "M25_Eli_Pinched", Step::Air}}); }
		if (In.bRuns && In.bWayOut && In.bDuct && Once(FanRuns)) { Tell({{1.5, K::Say, "M25_Priya_Candle", Step::Air}}); }
		if (In.bLowest && Once(Lowest25)) { Tell({{0.6, K::Say, "M25_Eli_Burns", Step::Air}, {0.6, K::Say, "M25_Priya_NotKneeling", Step::Cache}}); }
		break;
	case Step::Cache:
		if (In.bLine && Once(Line25)) { Tell({{0.8, K::Say, "M25_Priya_Line", Step::Cache}, {1.0, K::Say, "M25_Eli_Line", Step::Cache}, {1.4, K::Say, "M25_Eli_Who", Step::Cache}, {0.8, K::Say, "M25_Priya_Sevens", Step::Cache}}); }
		if (In.bBox && Once(Box25)) { Tell({{0.8, K::Say, "M25_Priya_Sweets", Step::Cache}, {1.0, K::Say, "M25_Eli_Dust", Step::Cache}, {0.8, K::Say, "M25_Priya_Meant", Step::Cache}}); }
		if (In.bWinze && Once(Winze25)) { Tell({{0.8, K::Say, "M25_Priya_Winze", Step::Cache}, {0.8, K::Say, "M25_Eli_Groove", Step::Cache}, {1.0, K::Say, "M25_Priya_Up", Step::Cache}, {0.6, K::Say, "M25_Eli_Up", Step::Cache}}); }
		break;
	case Step::Back:
		if (In.bShut && Once(Shut25)) { Tell({{0.6, K::Say, "M25_Eli_Wedge", Step::Back}}); }
		break;
	default: break;
	}
}

// She has knelt down by the third bolt. Two and a half sentences.
void Mission::Falls(double Dt, const Input& In, std::vector<Cue>& Out)
{
	if (Now != Step::Drift || !In.bSheReads || bFell) { return; }
	if (Once(SheSees))
	{
		Beats.clear();
		Tell({{0.2, CueKind::Say, "M25_Priya_Third", Step::Drift}});
	}
	if (In.bSpoken || !Beats.empty()) { return; }
	Reading += Dt;
	if (Reading < T.Reads) { return; }
	bFell = true;
	Cue C;
	C.Kind = CueKind::SheFalls;
	Out.push_back(C);
}

// The wedge is in. A long silence, and then something counts to three.
void Mission::Knocking(double Dt, const Input& In, std::vector<Cue>& Out)
{
	if (Now != Step::Back || (Told & (1ull << Shut25)) == 0ull || Knocked >= Knocks || !Beats.empty()) { return; }
	if (KnockIn < 0.0)
	{
		if (In.bSpoken || Quiet < 0.5) { return; }
		KnockIn = T.Silence;
	}
	KnockIn -= Dt;
	if (KnockIn > 0.0) { return; }
	++Knocked;
	KnockIn = T.Between;
	Clock = 0.0;
	Cue C;
	C.Kind = CueKind::Knock;
	C.Number = Knocked;
	Out.push_back(C);
	if (Knocked == Knocks && Once(Did)) { Tell({{2.2, CueKind::Say, "M25_Priya_Did", Step::Back}, {0.9, CueKind::Say, "M25_Eli_Did", Step::Back}}); }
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
	case Step::Knock: return Say25("Go after the knocking");
	case Step::Door:
		if (In.Read < Readings) { return Say25(Have.bMeter ? (In.Read == 0 ? "Hold the meter in, up high" : "And now down low") : (In.Read == 0 ? "Hold a candle in, up high" : "And now down low")); }
		return Say25("Knock the wedge out");
	case Step::Drift: return Say25(In.Along < 0.7 ? "Duck under the lintel" : In.Looked < 2 ? "Look at the bolt in the wall" : "");
	case Step::Down: return Say25("Hold E to pull her up the slope. Let go to stand up and breathe", "Hold X to pull her up the slope. Let go to stand up and breathe");
	case Step::Fresh: return Say25("");
	case Step::Air:
		if (In.bRuns && !In.bWayOut) { return Say25("Turn the fan off"); }
		if (!In.bFan) { return Say25("Fetch the fan from the yard and set it down in good air"); }
		if (!In.bDuct) { return Say25("Take the end of the duct down into the dip"); }
		if (!In.bWayOut) { return Say25("Find the second door, past the dip. Stay upright"); }
		if (!In.bRuns) { return Say25("Start the fan"); }
		return Say25("Light the stubs on the wall. The lowest one has to burn");
	case Step::Cache:
		if (!In.bLine) { return Say25("Read what she was reading"); }
		return Say25(!In.bBox ? "Look at what somebody has left here" : !In.bWinze ? "See where the bolts go" : "");
	case Step::Back: return Say25(!In.bOut ? "Back to the yard, the both of you" : !In.bShut ? "Shut the door and put the wedge in" : "");
	default: return Say25("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Knock, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In);
	Falls(Dt, In, Out);
	Knocking(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(In);
	}
	// while she lies there the help text does not wait for anybody to finish a sentence
	if (Now == Step::Done || (Now != Step::Down && (In.bBusy || !Beats.empty() || In.bSpoken))) { return Out; }
	const Cue C = Help(In);
	if (C.Text != HelpFor)
	{
		HelpFor = C.Text;
		HelpIn = (std::min)(HelpIn, Now == Step::Down ? 0.4 : T.StartDelay);
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !C.Text.empty())
	{
		HelpIn = Now == Step::Down ? 12.0 : T.RemindEvery;
		Out.push_back(C);
	}
	return Out;
}
}  // namespace TD::Mission::BadAir
