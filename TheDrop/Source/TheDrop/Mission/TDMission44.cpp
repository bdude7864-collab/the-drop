// THE DROP - mission 4.4 "Storm", see the header.
#include "TDMission44.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace TD::Mission::Storm44
{
namespace
{
const char* const Names44[] = {"lake", "pull", "smudge", "bank", "phone", "leave", "lamp", "done"};
const char* const Things44[] = {"Core", "Drill", "Bag", "Food", "Stove", "Aid", "Batteries", "Rope", "Slate"};
constexpr double Kilos44[] = {2.1, 3.8, 2.4, 1.6, 1.1, 1.2, 0.9, 6.5, 0.6};
enum Once44
{
	Uphill44 = 0, Under44, Cut44, Seen44, Out44, Said44, Rings44, Answered44, Talked44, Gear44, Clip44, Clipped44, Back44, Dark44,
	Swept44, Late44                                                  // may come at any time, or not at all
};
}  // namespace

const char* StepName(Step S) { return Names44[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names44[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

const char* ThingName(Thing T) { return Things44[static_cast<int>(T)]; }
double ThingKg(Thing T) { return Kilos44[static_cast<int>(T)]; }

// ------------------------------------------------------------------ what they take
bool Load::Turn(Thing T)
{
	bool& b = bIs[static_cast<int>(T)];
	b = !b;
	return b;
}

double Load::Kg() const
{
	double Sum = 0.0;
	for (int I = 0; I < Things; ++I) { Sum += bIs[I] ? Kilos44[I] : 0.0; }
	return Sum;
}

std::string Load::Says() const
{
	const int All = static_cast<int>(std::floor(Minutes() + 0.5));
	char Text[32];
	std::snprintf(Text, sizeof(Text), "%d h %02d", All / 60, All % 60);
	return Text;
}

// ------------------------------------------------------------------ the mission
bool Mission::Once(int Bit)
{
	if (Has(Bit)) { return false; }
	Told |= 1ull << Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }

double Mission::Rising(double Left) const { return Now <= Step::Pull ? 0.15 + 0.35 * std::min(1.0, std::max(0.0, (StartsAt - Left) / (StartsAt - CutAt))) : 0.65 + 0.35 * std::min(1.0, std::max(0.0, (GoesOnAt - Left) / GoesOnAt)); }

double Mission::GetFear() const
{
	switch (Now)
	{
	case Step::Lake: return 0.15;
	case Step::Pull: return std::min(1.0, 0.45 + 0.12 * Sweeps);
	case Step::Smudge: return Has(Seen44) ? 0.35 : std::min(1.0, 0.6 + 0.10 * Sweeps);
	case Step::Bank: return 0.3;
	case Step::Phone: return 0.2;
	case Step::Leave: case Step::Lamp: case Step::Done: return 0.25;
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
	const auto Do = [&Out](K Kind, const char* Text = "", int Count = 0) { Cue C; C.Kind = Kind; C.Text = Text; C.Count = Count; Out.push_back(C); };
	switch (Next)
	{
	case Step::Lake:
		Tell({{3.0, K::There, "M44_Lena_Uphill", Step::Lake}, {0.7, K::Say, "M44_Eli_Know", Step::Lake}, {0.6, K::There, "M44_Lena_Somewhere", Step::Lake}, {1.4, K::There, "M44_Lena_Pull", Step::Lake}, {0.8, K::There, "M44_Lena_Hums", Step::Lake},
			{0.7, K::Say, "M44_Eli_Lets", Step::Lake}, {0.5, K::There, "M44_Lena_Then", Step::Lake}, {1.0, K::There, "M44_Lena_First", Step::Lake}, {0.4, K::Under, "", Step::Lake}});
		break;
	case Step::Pull: break;
	case Step::Smudge: Do(K::Cut, "", static_cast<int>(GoesOnAt)); break;
	case Step::Bank:
		Tell({{2.6, K::Say, "M44_Eli_Stone", Step::Bank}, {0.7, K::There, "M44_Lena_Down", Step::Bank}, {0.8, K::Say, "M44_Eli_On", Step::Bank}, {1.6, K::There, "M44_Lena_Eighty", Step::Bank}, {0.8, K::Rings, "", Step::Bank}});
		break;
	case Step::Phone:
		Tell({{0.5, K::Radio, "M44_Moss_Where", Step::Phone}, {0.6, K::Say, "M44_Eli_Lake", Step::Phone}, {0.8, K::Radio, "M44_Moss_Sky", Step::Phone}, {0.8, K::Radio, "M44_Priya_Rain", Step::Phone}, {0.6, K::There, "M44_Lena_Got", Step::Phone},
			{0.6, K::Radio, "M44_Priya_Old", Step::Phone}, {1.6, K::Radio, "M44_Priya_Six", Step::Phone}, {1.8, K::Radio, "M44_Theo_Long", Step::Phone}, {0.6, K::Say, "M44_Eli_Four", Step::Phone}, {1.0, K::Radio, "M44_Theo_Right", Step::Phone},
			{0.9, K::There, "M44_Lena_Ropes", Step::Phone}, {0.6, K::Radio, "M44_Moss_Every", Step::Phone}, {1.0, K::Radio, "M44_Priya_Kilo", Step::Phone}, {1.0, K::Radio, "M44_Theo_Kettle", Step::Phone}});
		break;
	case Step::Leave:
		Do(K::Spread);
		Tell({{0.8, K::There, "M44_Lena_All", Step::Leave}, {0.7, K::Say, "M44_Eli_Pounds", Step::Leave}, {0.6, K::There, "M44_Lena_Paid", Step::Leave}, {0.8, K::There, "M44_Lena_Choose", Step::Leave}, {0.2, K::Rope, "", Step::Leave}});
		break;
	case Step::Lamp:
		Tell({{1.4, K::Say, "M44_Eli_Still", Step::Lamp}, {0.7, K::There, "M44_Lena_Leave", Step::Lamp}, {0.8, K::Say, "M44_Eli_Who", Step::Lamp}, {1.8, K::There, "M44_Lena_Might", Step::Lamp}});
		break;
	case Step::Done: Do(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, Under44 + 1, Cut44 + 1, Out44 + 1, Answered44 + 1, Talked44 + 1, Clipped44 + 1, Dark44 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Pulls = Holds = Sweeps = Commented = 0;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Lake: return Has(Under44);
	case Step::Pull: return Has(Cut44);
	case Step::Smudge: return Has(Out44);
	case Step::Bank: return Has(Answered44);
	case Step::Phone: return Has(Talked44);
	case Step::Leave: return Has(Clipped44) && bSilent;
	case Step::Lamp: return Has(Dark44) && Beats.empty() && Clock > 4.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(double Dt, const Input& In)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	(void)Dt;
	Pulls += In.bPulled ? 1 : 0;
	Holds += In.bHeld ? 1 : 0;
	if (In.bSwept) { ++Sweeps; Once(Swept44); }
	switch (Now)
	{
	case Step::Lake: if (In.bUnder) { Once(Uphill44); Once(Under44); } break;
	case Step::Pull: if (In.Left <= CutAt) { Once(Cut44); } break;
	case Step::Smudge:
		if (In.Left <= SeesAt && Clock > 2.0) { Once(Seen44); }
		if (In.bUp) { Once(Seen44); Once(Out44); }
		break;
	case Step::Bank:
		if (bSilent && Clock > 2.0) { Once(Said44); Once(Rings44); }
		if (In.bPhone && Has(Rings44)) { Once(Answered44); }
		break;
	case Step::Phone: if (bSilent && Clock > 1.0) { Once(Talked44); } break;
	case Step::Leave:
		if (bSilent && Clock > 1.0) { Once(Gear44); Once(Clip44); }
		if (In.Turned >= 0 && In.Turned < Things)
		{
			const Thing What = static_cast<Thing>(In.Turned);
			// each of them has something to say about it once, when he takes it
			if (In.Pack.Is(What) && (Commented & (1 << In.Turned)) == 0)
			{
				Commented |= 1 << In.Turned;
				Tell({{0.2, K::There, std::string("M44_Take_") + ThingName(What), Step::Leave}});
			}
			Beats.insert(Beats.begin(), Beat{0.0, K::Tells, In.Pack.Says(), Step::Leave, 0});
			if (In.Pack.IsLate() && Once(Late44)) { Tell({{0.5, K::Radio, "M44_Priya_Late", Step::Leave}}); }
		}
		if (Has(Clip44) && In.bClips) { Once(Clipped44); }
		break;
	case Step::Lamp:
		if (In.bLooksBack) { Once(Back44); }
		if (bSilent && Clock > 3.0 && (Has(Back44) || Clock > 16.0) && Once(Dark44)) { Once(Back44); Tell({{2.2, K::Out, "", Step::Lamp}, {3.4, K::Prompt, "", Step::Lamp}}); }
		break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	while (!Beats.empty() && (Beats.front().Kind == CueKind::Tells || (!In.bSpoken && Quiet >= Beats.front().Wait)))
	{
		Cue C;
		C.Kind = Beats.front().Kind;
		C.Text = Beats.front().Text;
		C.Count = Beats.front().Count;
		Beats.erase(Beats.begin());
		const bool bPause = C.Kind == CueKind::Prompt && C.Text.empty(), bWords = C.Kind == CueKind::Say || C.Kind == CueKind::There || C.Kind == CueKind::Radio;
		if (C.Kind != CueKind::Tells) { Quiet = 0.0; }
		if (!bPause) { Out.push_back(C); }
		if (bWords || bPause || Beats.empty() || Beats.front().Wait > 0.0) { break; }
	}
}

std::string Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Lake: return "{use} One hand on the line, and under";
	case Step::Pull:
		if (Pulls < 3) { return "{swim} One hand, and then the other"; }
		if (Holds < 2) { return "When the line hums: hold {use}, both hands, until it has gone by"; }
		return In.Tired > 0.85 ? "Your arms are done. Hold {use} and wait a moment" : "";
	case Step::Smudge: return Clock > 45.0 && Pulls < 4 ? "{swim} One hand, and then the other" : In.Tired > 0.85 ? "Your arms are done. Hold {use} and wait a moment" : "";
	case Step::Bank: return Has(Rings44) ? "The telephone: {use}" : "";
	case Step::Leave: return !Has(Clip44) ? "" : In.Pack.Kg() <= 0.0 && Clock < 40.0 ? "{use} picks a thing up, or puts it back. Every kilo is five minutes" : "The way out, when you've got what you need: {use}";
	case Step::Lamp: return Has(Back44) ? "" : "Look back";
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Lake, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(Dt, In);
	while (Now != Step::Done && IsDone(In)) { Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out); }
	if (Now == Step::Done || In.bBusy || In.bSpoken || (!Beats.empty() && Now != Step::Pull && Now != Step::Smudge)) { return Out; }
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
}  // namespace TD::Mission::Storm44
