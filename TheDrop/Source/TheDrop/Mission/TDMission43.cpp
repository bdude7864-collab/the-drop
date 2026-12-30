// THE DROP - mission 4.3 "DW-3", see the header.
#include "TDMission43.h"

#include <algorithm>
#include <cmath>

namespace TD::Mission::Well43
{
namespace
{
const char* const Names43[] = {"float", "stars", "dark", "pipe", "box", "read", "kick", "eye", "point", "done"};
enum Once43
{
	Off43 = 0, Sky43, Told43, Third43, Hum43, Steel43, Card43, Took43, Given43, Stairs43, Found43, Kept43, Start43, Over43, Light43, Choice43, Gone43, Beep43, Said43,
	Wrong43, Stare43, Lit43                                          // may come at any time, or not at all
};
}  // namespace

const char* StepName(Step S) { return Names43[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names43[I]) { return static_cast<Step>(I); }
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

double Mission::GetFear() const
{
	const auto Calms = [](double From, double To, double Over, double Clock_) { return To + (From - To) * std::exp(-Clock_ / Over); };
	switch (Now)
	{
	case Step::Float: return 0.35;
	case Step::Stars: return Calms(0.35, 0.03, 12.0, Clock);
	case Step::Dark: return 0.08;
	case Step::Pipe: case Step::Box: case Step::Read: return 0.05;
	case Step::Kick: return Has(Over43) ? 0.45 : 0.95;
	case Step::Eye: return Has(Light43) ? 0.6 : 0.4;
	case Step::Point: case Step::Done: return 0.3;
	}
	return 0.0;
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto Do = [&Out](K Kind, const char* Text = "") { Cue C; C.Kind = Kind; C.Text = Text; Out.push_back(C); };
	switch (Next)
	{
	case Step::Float: Tell({{3.5, K::Say, "M43_Eli_Nothing", Step::Float}, {0.7, K::There, "M43_Lena_Lamp", Step::Float}}); break;
	case Step::Stars: Tell({{3.2, K::Say, "M43_Eli_Off", Step::Stars}, {0.8, K::There, "M43_Lena_Wait", Step::Stars}}); break;
	case Step::Dark:
		Tell({{1.6, K::There, "M43_Lena_Find", Step::Dark}, {0.8, K::Say, "M43_Eli_None", Step::Dark}, {0.6, K::There, "M43_Lena_Him", Step::Dark}});
		break;
	case Step::Pipe: Tell({{0.6, K::Say, "M43_Eli_Got", Step::Pipe}, {0.8, K::There, "M43_Lena_Now", Step::Pipe}}); break;
	case Step::Box: Do(K::Box); Tell({{0.6, K::There, "M43_Lena_Round", Step::Box}}); break;
	case Step::Read:
		Tell({{0.8, K::There, "M43_Lena_Hands", Step::Read}, {0.2, K::Reader, "", Step::Read}, {0.8, K::There, "M43_Lena_Every", Step::Read}, {0.7, K::There, "M43_Lena_Back", Step::Read}});
		break;
	case Step::Kick: break;
	case Step::Eye: break;
	case Step::Point: break;
	case Step::Done: Do(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Off43 + 1, Told43 + 1, Hum43 + 1, Card43 + 1, Took43 + 1, Kept43 + 1, Over43 + 1, Gone43 + 1, Said43 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Hits = Blinded = Misses = 0;
	Unlit = 0.0;
	bWasLamp = Next < Step::Stars;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Float: return Has(Off43);
	case Step::Stars: return Has(Told43) && bSilent;
	case Step::Dark: return In.bTouches && Clock > 2.0;
	case Step::Pipe: return Has(Card43) && bSilent;
	case Step::Box: return Has(Took43) && bSilent;
	case Step::Read: return Has(Kept43) && bSilent;
	case Step::Kick: return Has(Over43) && bSilent;
	case Step::Eye: return Has(Gone43) && bSilent;
	case Step::Point: return Has(Said43) && bSilent && Quiet > 1.8;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(double Dt, const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	Unlit = In.bLamp ? 0.0 : Unlit + Dt;
	// whoever puts his lamp on puts them out
	if ((Now == Step::Stars || Now == Step::Dark) && In.bLamp && !bWasLamp && Blinded < 3)
	{
		static const char* const Says[] = {"M43_Lena_Out", "M43_Lena_Out2", "M43_Lena_Out3"};
		Tell({{0.8, K::There, Says[Blinded], Step::Dark}});
		++Blinded;
	}
	bWasLamp = In.bLamp;

	switch (Now)
	{
	case Step::Float: if (!In.bLamp && Unlit > 0.6) { Once(Off43); } break;
	case Step::Stars:
		if (!Has(Sky43) && bSilent && In.Dark > 0.55 && In.Share > 0.4 && Clock > 9.0)
		{
			Once(Sky43);
			Tell({{0.4, K::Say, "M43_Eli_Sky", Step::Stars}, {1.6, K::There, "M43_Lena_No", Step::Stars}, {2.4, K::Say, "M43_Eli_Looks", Step::Stars}, {0.7, K::There, "M43_Lena_Meant", Step::Stars},
				{1.8, K::Say, "M43_Eli_What", Step::Stars}, {0.6, K::There, "M43_Lena_Worms", Step::Stars}, {2.0, K::Say, "M43_Eli_Many", Step::Stars}, {0.8, K::There, "M43_Lena_Spring", Step::Stars}});
		}
		else if (Has(Sky43) && bSilent) { Once(Told43); }
		break;
	case Step::Dark:
		if (Clock > 4.0 && In.Far < 27.0 && Beats.empty() && Once(Third43)) { Tell({{0.0, K::Say, "M43_Eli_Wrong", Step::Dark}, {0.6, K::There, "M43_Lena_Wall", Step::Dark}}); }
		if (Clock > 4.0 && In.Far < 13.0 && Beats.empty() && Once(Hum43)) { Once(Third43); Tell({{0.0, K::Say, "M43_Eli_Hear", Step::Dark}, {0.6, K::There, "M43_Lena_Teeth", Step::Dark}}); }
		break;
	case Step::Pipe:
		if (In.bLamp && bSilent && Clock > 1.5 && Once(Steel43))
		{
			Tell({{1.6, K::Say, "M43_Eli_Three", Step::Pipe}, {0.6, K::There, "M43_Lena_Word", Step::Pipe}, {1.4, K::Say, "M43_Eli_Go", Step::Pipe}, {0.6, K::There, "M43_Lena_Shed", Step::Pipe},
				{1.8, K::Say, "M43_Eli_Rims", Step::Pipe}, {0.7, K::There, "M43_Lena_Rims", Step::Pipe}});
		}
		else if (Has(Steel43) && bSilent) { Once(Card43); }
		break;
	case Step::Box:
		if (In.bBox && Once(Took43))
		{
			Beats.clear();
			Tell({{0.8, K::Say, "M43_Eli_Lunch", Step::Box}, {0.6, K::There, "M43_Lena_Lunch", Step::Box}, {1.6, K::Say, "M43_Eli_OnHis", Step::Box}, {0.8, K::There, "M43_Lena_OnHim", Step::Box},
				{1.4, K::Say, "M43_Eli_How", Step::Box}, {0.6, K::There, "M43_Lena_Shaft", Step::Box}, {1.6, K::Say, "M43_Eli_Far", Step::Box}, {0.8, K::There, "M43_Lena_Ninety", Step::Box}, {2.4, K::Prompt, "", Step::Box}});
		}
		break;
	case Step::Read:
		if (bSilent && !Has(Given43) && Clock > 1.0) { Once(Given43); Clock = 0.0; }
		if (!Has(Given43)) { break; }
		if (In.bSteps && bSilent && Once(Stairs43)) { Tell({{0.3, K::Say, "M43_Eli_Stairs", Step::Read}, {0.6, K::There, "M43_Lena_Oil", Step::Read}}); }
		if (In.Tried > Misses && !Has(Found43))
		{
			Misses = In.Tried;
			if (Beats.empty()) { Tell({{0.2, K::There, Misses % 2 ? "M43_Lena_Not" : "M43_Lena_Not2", Step::Read}}); }
		}
		if (In.bFound && Once(Found43))
		{
			Once(Stairs43);
			Beats.clear();
			Tell({{0.6, K::Say, "M43_Eli_NoStep", Step::Read}, {0.6, K::There, "M43_Lena_When", Step::Read}, {0.9, K::Say, "M43_Eli_Days", Step::Read}, {1.8, K::There, "M43_Lena_Nine", Step::Read}, {0.8, K::Say, "M43_Eli_Twice", Step::Read},
				{0.8, K::There, "M43_Lena_Hurry", Step::Read}, {1.6, K::There, "M43_Lena_Look", Step::Read}, {1.4, K::Say, "M43_Eli_Up", Step::Read}, {1.0, K::There, "M43_Lena_Street", Step::Read}, {2.6, K::There, "M43_Lena_Once", Step::Read},
				{1.6, K::Takes, "", Step::Read}, {1.2, K::There, "M43_Lena_Mine", Step::Read}, {1.0, K::Say, "M43_Eli_Keep", Step::Read}, {0.7, K::There, "M43_Lena_Keep", Step::Read}});
		}
		else if (Has(Found43) && bSilent) { Once(Kept43); }
		break;
	case Step::Kick:
		if (Clock > 3.5 && Once(Start43)) { Tell({{0.0, K::Pump, "", Step::Kick}, {0.9, K::There, "M43_Lena_Hold", Step::Kick}}); Clock = 0.0; }
		if (In.bHit && Hits < 9)
		{
			++Hits;
			Tell({{0.0, K::Struck, "", Step::Kick}});
			if (Hits == 1) { Tell({{1.6, K::There, "M43_Lena_In", Step::Kick}}); }
		}
		if (Has(Start43) && !In.bShakes && Clock > 6.0 && Once(Over43))
		{
			Beats.clear();
			Tell({{0.0, K::Still, "", Step::Kick}, {3.4, K::Say, "M43_Eli_That", Step::Kick}, {0.8, K::There, "M43_Lena_Tries", Step::Kick}});
			if (Hits > 0) { Tell({{1.0, K::There, "M43_Lena_Head", Step::Kick}, {0.6, K::Say, "M43_Eli_Head", Step::Kick}}); }
		}
		break;
	case Step::Eye:
		if (Clock > 2.5 && Once(Light43)) { Tell({{0.0, K::Camera, "", Step::Eye}, {2.2, K::Say, "M43_Eli_Light", Step::Eye}, {0.5, K::There, "M43_Lena_Camera", Step::Eye}, {0.5, K::There, "M43_Lena_Know", Step::Eye}, {0.0, K::Shows, "", Step::Eye}}); }
		if (Has(Light43) && !In.bGone)
		{
			if (Beats.empty()) { Once(Choice43); }
			if (In.bSeen && Once(Stare43)) { bWasSeen = true; Tell({{0.6, K::Say, "M43_Eli_Me", Step::Eye}, {0.6, K::There, "M43_Lena_Back2", Step::Eye}}); }
			if (In.bShown && !bWasShown) { bWasShown = true; Tell({{0.8, K::There, "M43_Lena_Read", Step::Eye}}); }
		}
		if (In.bGone && !Has(Gone43))
		{
			Once(Choice43);
			Once(Gone43);
			Beats.clear();
			if (bWasShown) { Tell({{1.6, K::Say, "M43_Eli_Read", Step::Eye}, {0.7, K::There, "M43_Lena_Pipe", Step::Eye}}); }
			else if (bWasSeen) { Tell({{1.6, K::There, "M43_Lena_Knows", Step::Eye}, {0.8, K::Say, "M43_Eli_Good", Step::Eye}, {0.7, K::There, "M43_Lena_True", Step::Eye}}); }
			else { Tell({{1.6, K::Say, "M43_Eli_Past", Step::Eye}, {0.8, K::There, "M43_Lena_Nobody", Step::Eye}}); }
		}
		break;
	case Step::Point:
		if (Clock > 3.0 && Once(Beep43))
		{
			Once(Said43);
			Tell({{0.0, K::Beeps, "", Step::Point}, {1.4, K::Say, "M43_Eli_Beep", Step::Point}, {0.6, K::There, "M43_Lena_Ten", Step::Point}, {2.6, K::There, "M43_Lena_Wrong", Step::Point}, {0.7, K::Say, "M43_Eli_Is", Step::Point},
				{0.9, K::There, "M43_Lena_Four", Step::Point}, {1.0, K::Say, "M43_Eli_Lot", Step::Point}, {2.2, K::There, "M43_Lena_Ever", Step::Point}});
		}
		break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	// the pump does not wait until somebody has finished
	while (!Beats.empty() && (Beats.front().Kind == CueKind::Struck || (!In.bSpoken && Quiet >= Beats.front().Wait)))
	{
		Cue C;
		C.Kind = Beats.front().Kind;
		C.Text = Beats.front().Text;
		C.Count = Beats.front().Count;
		Beats.erase(Beats.begin());
		const bool bPause = C.Kind == CueKind::Prompt && C.Text.empty(), bWords = C.Kind == CueKind::Say || C.Kind == CueKind::There;
		if (C.Kind != CueKind::Struck) { Quiet = 0.0; }
		if (!bPause) { Out.push_back(C); }
		if (bWords || bPause || Beats.empty() || Beats.front().Wait > 0.0) { break; }
	}
}

std::string Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Float: return "{lamp} Lamp off";
	case Step::Stars: return In.bLamp ? "{lamp} Lamp off" : !In.bLooksUp && Clock > 14.0 ? "Look up" : "";
	case Step::Dark: return In.bLamp ? "{lamp} Lamp off, or there's nothing to go by" : In.Far < 2.4 ? "{use} feels for it" : "Look up, and swim to where there aren't any";
	case Step::Pipe: return !In.bLamp ? "{lamp} Now you can have the lamp" : "";
	case Step::Box: return Has(Took43) ? "" : "Round the other side of the pipe. {use} takes the box";
	case Step::Read:
		if (!Has(Given43) || Has(Found43)) { return ""; }
		if (!In.bTurned) { return "{left} and {right} go back and on. {up} looks closer"; }
		if (!In.bSteps) { return "Closer. {up} and {down}"; }
		return Clock > 70.0 ? "Go back from the end. It's not three weeks before the street. {use} puts a mark" : "Where does it stop having steps? {use} puts a mark there";
	case Step::Kick: return Has(Start43) && !Has(Over43) && !In.bHolds ? "{use} Both arms round the pipe" : "";
	case Step::Eye:
		if (!Has(Light43) || In.bGone || Has(Stare43)) { return ""; }
		return Has(Choice43) ? "Keep the pipe between you and it. Or don't. {use} holds the box up to it" : "";
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Float, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(Dt, In);
	while (Now != Step::Done && IsDone(In)) { Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out); }
	if (Now == Step::Done || In.bBusy || In.bSpoken || (!Beats.empty() && Now != Step::Dark && Now != Step::Kick && Now != Step::Eye)) { return Out; }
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
}  // namespace TD::Mission::Well43
