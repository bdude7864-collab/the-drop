// THE DROP - mission 4.2 "The Sump", see the header.
#include "TDMission42.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Sump42
{
namespace
{
const char* const Names42[] = {"bank", "lamp", "check", "breath", "line", "end", "brown", "slot", "fin", "share", "lost", "up", "air", "done"};
const char* const Things42[] = {"None", "Loop", "Light", "Mask", "Bottle", "Reel", "Lamp", "Lime"};
enum Once42
{
	Bank42 = 0, Put42, Worn42, Blind42, Bye42, Bored42, Wet42, Went42, Dark42, Tug42, Answer42, Hum42, Again42, Meets42, Hose42, Given42, Fell42, Tied42, Found42, Head42, Said42,
	Self42, Clip42, Off42                                            // may come at any time, or not at all
};
constexpr int Seven42 = static_cast<int>(sizeof(Asked) / sizeof(Asked[0])), Two42 = static_cast<int>(sizeof(AskedBlind) / sizeof(AskedBlind[0]));
constexpr double Pumping42 = 26.0;                                   // s until the water comes back
}  // namespace

const char* StepName(Step S) { return Names42[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names42[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

const char* ThingName(Thing T) { return Things42[static_cast<int>(T)]; }

bool Mission::Once(int Bit)
{
	if (Has(Bit)) { return false; }
	Told |= 1ull << Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }

Thing Mission::GetAsked() const
{
	if (Now != Step::Check || !bAsks) { return Thing::None; }
	return Has(Worn42) ? AskedBlind[AtBlind] : Asked[At];
}

double Mission::GetFear() const
{
	const auto Calms = [](double From, double To, double Over, double Clock_) { return To + (From - To) * std::exp(-Clock_ / Over); };
	switch (Now)
	{
	case Step::Bank: case Step::Lamp: case Step::Check: return 0.05;
	case Step::Breath: return Calms(0.5, 0.05, 14.0, Clock);
	case Step::Line: return Calms(0.45, 0.12, 30.0, Clock);
	case Step::End: return 0.10;
	case Step::Brown: return Calms(0.85, 0.32, 35.0, Clock) + (Has(Dark42) ? 0.0 : 0.15);
	case Step::Slot: return 0.45;
	case Step::Fin: return Has(Meets42) ? 1.0 : 0.5;
	case Step::Share: return Has(Given42) ? 0.75 : 0.95;
	case Step::Lost: return Has(Tied42) ? 0.7 : 0.95;
	case Step::Up: return Calms(0.6, 0.15, 25.0, Clock);
	case Step::Air: case Step::Done: return Calms(0.4, 0.05, 15.0, Clock);
	}
	return 0.0;
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = StuckFor = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto Do = [&Out](K Kind, const char* Text = "") { Cue C; C.Kind = Kind; C.Text = Text; Out.push_back(C); };
	switch (Next)
	{
	case Step::Bank:
		Tell({{2.5, K::Say, "M42_Eli_Wall", Step::Bank}, {0.7, K::There, "M42_Lena_Door", Step::Bank}, {0.9, K::Say, "M42_Eli_Puddle", Step::Bank}, {1.4, K::Radio, "M42_Theo_Look", Step::Bank}, {0.7, K::Say, "M42_Eli_Look", Step::Bank},
			{0.8, K::Radio, "M42_Theo_End", Step::Bank}, {1.4, K::There, "M42_Lena_Camp", Step::Bank}, {0.9, K::Radio, "M42_Moss_Five", Step::Bank}});
		break;
	case Step::Lamp: Do(K::Stone); Tell({{0.8, K::There, "M42_Lena_Put", Step::Lamp}}); break;
	case Step::Check:
		Do(K::Suit);
		Tell({{5.0, K::Say, "M42_Eli_Neck", Step::Check}, {0.7, K::There, "M42_Lena_Neck", Step::Check}, {1.0, K::There, "M42_Lena_Seven", Step::Check}});
		break;
	case Step::Breath: Do(K::Edge); Tell({{0.8, K::There, "M42_Lena_Face", Step::Breath}, {0.6, K::Say, "M42_Eli_Long", Step::Breath}, {0.5, K::There, "M42_Lena_Boring", Step::Breath}}); break;
	case Step::Line:
		Tell({{1.2, K::There, "M42_Lena_Hand", Step::Line}, {0.8, K::There, "M42_Lena_Tie", Step::Line}, {0.6, K::Say, "M42_Eli_Rope", Step::Line}, {0.5, K::There, "M42_Lena_Rope", Step::Line},
			{0.9, K::Say, "M42_Eli_Both", Step::Line}, {0.6, K::There, "M42_Lena_Both", Step::Line}, {1.0, K::There, "M42_Lena_Slow", Step::Line}, {0.8, K::Goes, "", Step::Line}, {2.5, K::Water, "", Step::Line}});
		break;
	case Step::End: Tell({{0.8, K::Slate, "ends", Step::End}, {5.5, K::Slate, "ours", Step::End}, {3.4, K::Slate, "", Step::End}, {0.8, K::Squeeze, "", Step::End, 2}, {1.2, K::Goes, "", Step::End}}); break;
	case Step::Brown: Do(K::Hum); Since = 0.0; break;
	case Step::Slot: break;
	case Step::Fin: break;
	case Step::Share: Do(K::Ask); break;
	case Step::Lost: Do(K::Ask); NextPull = 40.0; break;
	case Step::Up: break;
	case Step::Air: break;
	case Step::Done: Do(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Bank42 + 1, Put42 + 1, Bye42 + 1, Bored42 + 1, Wet42 + 1, Went42 + 1, Again42 + 1, Again42 + 1, Meets42 + 1, Fell42 + 1, Found42 + 1, Head42 + 1, Said42 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	bShut = bAsks = false;
	At = Next > Step::Check ? Seven42 - 1 : 0;
	AtBlind = Next > Step::Check ? Two42 - 1 : 0;
	Wrong = Pulled = Passed = 0;
	Astray = 0.0;
	Since = 999.0;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Bank: return Has(Bank42) && bSilent;
	case Step::Lamp: return Has(Put42) && bSilent;
	case Step::Check: return Has(Bye42) && bSilent;
	case Step::Breath: return Has(Bored42) && bSilent;
	case Step::Line: return In.bWet && In.In >= EndsAt;
	case Step::End: return Has(Went42) && In.In >= BrownFrom;
	case Step::Brown: return In.In >= SlotFrom;
	case Step::Slot: return In.In >= SlotTo;
	case Step::Fin: return Has(Meets42) && Beats.empty();
	case Step::Share: return Has(Fell42) && Beats.empty();
	case Step::Lost: return Has(Found42);
	case Step::Up: return Has(Head42) && In.bUp;
	case Step::Air: return Has(Said42) && bSilent && Quiet > 2.6;
	case Step::Done: return false;
	}
	return false;
}

void Mission::AskNext()
{
	using K = CueKind;
	const Thing Next = Has(Worn42) ? AskedBlind[AtBlind] : Asked[At];
	bAsks = true;
	Clock = 0.0;                                                     // since she asked
	Pulled = 0;                                                      // how often he has reached for the lime
	Tell({{0.8, K::There, std::string("M42_Ask_") + ThingName(Next), Step::Check}, {0.0, K::Ask, ThingName(Next), Step::Check}});
}

void Mission::Touches(const Input& In)
{
	using K = CueKind;
	const Thing Want = GetAsked();
	if (Want == Thing::Lime)
	{
		// he cannot get there, whatever he does
		if (In.Hand != Thing::None) { ++Pulled; }
		if (Pulled < 2 && Clock < 9.0) { return; }
	}
	else if (In.Hand == Thing::None) { return; }
	else if (In.Hand != Want)
	{
		++Wrong;
		Tell({{0.3, K::There, std::string("M42_Is_") + ThingName(In.Hand), Step::Check}});
		if (Wrong == 1 || Wrong == 4) { Tell({{0.5, K::There, "M42_Lena_Again", Step::Check}}); }
		return;
	}
	bAsks = false;
	if (Has(Worn42))
	{
		if (++AtBlind < Two42) { return; }
		AtBlind = Two42 - 1;
		Once(Blind42);
		Tell({{0.6, K::There, "M42_Lena_Good", Step::Check}, {0.2, K::Opens, "", Step::Check}, {1.4, K::Radio, "M42_Theo_Long", Step::Check}, {0.7, K::There, "M42_Lena_Long", Step::Check}, {0.8, K::Radio, "M42_Theo_Late", Step::Check},
			{0.6, K::There, "M42_Lena_Late", Step::Check}, {1.0, K::Radio, "M42_Moss_On", Step::Check}});
		return;
	}
	if (Want == Thing::Lime) { Tell({{0.3, K::There, "M42_Got_Lime", Step::Check}, {0.1, K::Knocks, "", Step::Check}}); }
	else { Tell({{0.4, K::There, std::string("M42_Got_") + ThingName(Want), Step::Check}}); }
	if (Want == Thing::Lamp) { Tell({{0.4, K::Say, "M42_Eli_Off", Step::Check}, {0.5, K::There, "M42_Lena_Off", Step::Check}}); }
	if (++At < Seven42) { return; }
	At = Seven42 - 1;
	Once(Worn42);
	Tell({{1.2, K::There, "M42_Lena_Shut", Step::Check}, {0.2, K::Shut, "", Step::Check}});
}

void Mission::Listen(double Dt, const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	StuckFor = In.bStuck ? StuckFor + Dt : 0.0;
	if (bWasTie && !In.bAtTie && In.bHolds) { ++Passed; }
	bWasTie = In.bAtTie;

	// without the line in the mud
	const bool bMud = In.bWet && In.Sight < 1.2 && (Now == Step::Brown || Now == Step::Slot || (Now == Step::Fin && !Has(Meets42)) || Now == Step::Up);
	Astray = bMud && !In.bHolds && !In.bClipped ? Astray + Dt : 0.0;
	if (Astray > TooLong) { Astray = 0.0; Tell({{0.0, K::Again, "", Now}}); }

	switch (Now)
	{
	case Step::Bank: if (bSilent && Clock > 1.0) { Once(Bank42); } break;
	case Step::Lamp: if (In.bPlaced && Once(Put42)) { Tell({{0.9, K::Say, "M42_Eli_For", Step::Lamp}, {0.6, K::There, "M42_Lena_For", Step::Lamp}}); } break;
	case Step::Check:
		if (bAsks && bSilent) { Touches(In); }
		else if (bSilent && !bAsks && !Has(Blind42) && Clock > 1.0) { AskNext(); }
		else if (bSilent && Has(Blind42)) { Once(Bye42); }
		break;
	case Step::Breath:
		if (In.bKneels && In.Calm >= 8.0 && Once(Bored42))
		{
			Beats.clear();
			Tell({{0.3, K::Squeeze, "", Step::Breath, 2}, {1.3, K::Lifts, "", Step::Breath}, {1.8, K::Say, "M42_Eli_Shrimp", Step::Breath}, {0.6, K::There, "M42_Lena_Shrimp", Step::Breath}, {1.1, K::There, "M42_Lena_Code", Step::Breath},
				{0.6, K::Say, "M42_Eli_Men", Step::Breath}, {0.5, K::There, "M42_Lena_Men", Step::Breath}});
		}
		break;
	case Step::Line: if (In.bWet) { Once(Wet42); } break;
	case Step::End: if (Beats.empty() && Clock > 2.0) { Once(Went42); } break;
	case Step::Brown:
	{
		const double Was = Since;
		Since += Dt;
		if (Was < Pumping42 && Since >= Pumping42) { Tell({{0.0, K::Back, "", Step::Fin}}); }
		if (In.Sight < 1.2 && !In.bLamp) { Once(Dark42); }
		if ((In.In > 107.0 || Clock > 75.0) && Since > Pumping42 + 16.0 && Once(Tug42)) { Tell({{0.0, K::Tug, "", Step::Brown, 2}}); Pulled = 1; }
		else if (Has(Tug42) && !Has(Answer42))
		{
			if (In.Signal == 2) { Once(Answer42); }
			else if (Quiet > (In.Signal > 0 ? 0.0 : 14.0) && Beats.empty() && Pulled < 4) { ++Pulled; Tell({{In.Signal > 0 ? 1.4 : 0.0, K::Tug, "", Step::Brown, 2}}); }
		}
		if (In.In > 128.0 && Since > Pumping42 + 16.0 && Once(Hum42)) { Since = 0.0; Tell({{0.0, K::Hum, "", Step::Fin}}); }
		break;
	}
	case Step::Slot:
	case Step::Fin:
	{
		const double Was = Since;
		Since += Dt;
		if (Was < Pumping42 && Since >= Pumping42) { Tell({{0.0, K::Back, "", Step::Fin}}); }
		if (Now == Step::Fin && In.bMeets && Once(Meets42)) { Beats.clear(); Tell({{1.6, K::Squeeze, "", Step::Fin, 3}, {1.6, K::Prompt, "", Step::Fin}}); }
		break;
	}
	case Step::Share:
		if (In.bClipped) { Once(Clip42); }
		if (!Has(Hose42))
		{
			if (In.Hand == Thing::Bottle) { Once(Hose42); Clock = 0.0; Tell({{0.0, K::Hose, "", Step::Share}}); }
			else if (In.Hand != Thing::None) { ++Wrong; Tell({{0.0, K::Prompt, std::string("is ") + ThingName(In.Hand), Step::Share}}); }
		}
		if (Has(Hose42) && In.bGives) { Once(Given42); }
		else if (Clock > 60.0 && !Has(Given42)) { Once(Hose42); Once(Given42); Once(Self42); }
		if (Has(Given42) && Once(Fell42))
		{
			Beats.clear();
			Tell({{0.0, K::Breathes, "", Step::Share}, {5.0, K::Squeeze, "", Step::Share, 1}, {3.6, K::Squeeze, "", Step::Share, 2}, {2.4, K::Falls, "", Step::Share}, {2.0, K::Prompt, "", Step::Share}});
		}
		break;
	case Step::Lost:
		if (!Has(Tied42))
		{
			if (In.Hand == Thing::Reel) { Once(Tied42); Clock = 0.0; Tell({{0.0, K::Ties, "", Step::Lost}}); }
			else if (In.Hand != Thing::None) { ++Wrong; Tell({{0.0, K::Prompt, std::string("is ") + ThingName(In.Hand), Step::Lost}}); }
		}
		else
		{
			if (In.bFound) { Once(Found42); }
			if (Clock > NextPull) { NextPull += 24.0; Tell({{0.0, K::Pulls, "", Step::Lost}}); }
		}
		break;
	case Step::Up: if (In.In >= HeadAt && Once(Head42)) { Tell({{0.0, K::Head, "", Step::Up}}); } break;
	case Step::Air:
		if (Clock > 0.2 && !Has(Said42))
		{
			Once(Said42);
			const Dive::Passage P;
			const bool bParty = In.Plan.Weighs() > 1.35 * Dive::Least(P).Weighs();
			Tell({{3.0, K::There, "M42_Lena_Hose", Step::Air}, {0.7, K::Say, "M42_Eli_Taste", Step::Air}, {0.5, K::There, "M42_Lena_Drain", Step::Air}});
			if (Has(Self42)) { Tell({{1.4, K::There, "M42_Lena_Self", Step::Air}}); }
			else { Tell({{1.4, K::Say, "M42_Eli_Left", Step::Air}, {0.7, K::There, "M42_Lena_Left", Step::Air}}); }
			Tell({{1.2, K::There, bParty ? "M42_Lena_Party" : "M42_Lena_Counted", Step::Air}, {1.6, K::Say, "M42_Eli_Nose", Step::Air}, {0.6, K::There, "M42_Lena_Nose", Step::Air}, {0.7, K::Say, "M42_Eli_Side", Step::Air},
				{2.6, K::Say, "M42_Eli_Hear", Step::Air}, {1.0, K::There, "M42_Lena_Hear", Step::Air}, {2.2, K::Say, "M42_Eli_Where", Step::Air}, {1.2, K::There, "M42_Lena_Where", Step::Air}});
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
	C.Count = Beats.front().Count;
	Beats.erase(Beats.begin());
	if (C.Kind == CueKind::Shut) { bShut = true; }
	if (C.Kind == CueKind::Opens) { bShut = false; }
	Quiet = 0.0;
	if (C.Kind == CueKind::Prompt && C.Text.empty()) { return; }     // only a pause
	Out.push_back(C);
}

std::string Mission::Help(const Input& In) const
{
	const bool bGropes = In.bWet && !In.bHolds && In.Sight < 1.2;
	const auto Along = [this, &In, bGropes]() -> std::string
	{
		if (bGropes) { return "Stop. Hold {use} and feel for the line"; }
		if (!In.bHolds) { return "{use} takes the line"; }
		if (In.Sight < 1.2 && In.bLamp && Clock > 6.0) { return "{lamp} Lamp off. All it shows you is mud"; }
		if (In.bAtTie && (Passed < 3 || StuckFor > 4.0)) { return "It's tied off here. {past} puts the other hand past it"; }
		if (In.Sight > 2.5 && !In.bLamp && Now == Step::Up) { return "{lamp} The lamp shows you something again"; }
		return "";
	};
	switch (Now)
	{
	case Step::Lamp: return Has(Put42) ? "" : "Put the lamp on the flat stone at the water's edge";
	case Step::Check: return GetAsked() == Thing::None ? "" : bShut ? "From memory. {use} puts your hand there" : "Look at yourself. {use} puts your hand there";
	case Step::Breath: return Has(Bored42) ? "" : !In.bKneels ? "Kneel down at the water's edge" : "Do nothing. No keys, no looking round. Leave the light green";
	case Step::Line: return !In.bWet ? "Follow her in" : !In.bHolds || In.bAtTie ? Along() : In.In < 6.0 ? "{swim} along the line. One hand stays on it" : "";
	case Step::End: return Has(Went42) ? Along() : "";
	case Step::Brown:
		if (In.bHolds && Has(Tug42) && !Has(Answer42) && Quiet > 3.0 && !(In.bLamp && In.Sight < 1.2)) { return "She has pulled twice: go. Twice {call} says you're there"; }
		return Along();
	case Step::Slot: return In.bHolds && (StuckFor > 4.0 || Clock > 24.0) && !In.bAtTie ? "The line goes through here. You don't. Feel for the way round it, and keep your hand on the line" : Along();
	case Step::Fin: return Has(Meets42) ? "" : Along();
	case Step::Share:
		if (Has(Given42)) { return ""; }
		if (Has(Hose42)) { return "Give it to her: {use}"; }
		if (!Has(Clip42) && In.bHolds && Clock < 14.0) { return "You need both hands. {clip} clips you on"; }
		return Clock > 26.0 ? "The bottle. Left side, under your arm: {use}" : Clock > 3.0 ? "Three is trouble. Her loop's no good. What's that for, and where is it?" : "";
	case Step::Lost:
		if (!Has(Tied42)) { return Clock > 24.0 ? "The reel. Right hip: {use}" : Clock > 4.0 ? "There's no line. What do you do before you go and look for it?" : ""; }
		if (In.bOldEnd) { return "That's the piece you came along. The arrow on it points home"; }
		return "Swim, and hold {use} to feel for the other end. The reel lets you go nine metres";
	case Step::Up: return Along();
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Bank, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(Dt, In);
	while (Now != Step::Done && IsDone(In)) { Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out); }
	if (Now == Step::Done || In.bBusy || In.bSpoken || (!Beats.empty() && Now < Step::Line)) { return Out; }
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
}  // namespace TD::Mission::Sump42
