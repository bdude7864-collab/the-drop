// THE DROP - mission 2.7 "The River", see the header.
#include "TDMission27.h"

#include <algorithm>

namespace TD::Mission::River
{
namespace
{
const char* const Names27[] = {"gap", "tags", "signals", "pitch", "bank", "line", "over", "fix", "camp", "lights", "done"};
enum Once27
{
	Squeezed27, One27, Two27, Three27, Four27, Noise27, Third27, Off27, Agreed27, What27, Walls27, Under27, Six27, Bolt27, Wet27, Marks27, Staff27, Nine27, Hooked27, Rule27, Creaks27, Boots27, Fetched27, Safe27,
	Turned27, Thread27, Holds27, SentOne, SentTwo, SheGoes27, Quiet27, Socks27, River27, Read27, Look27, More27, All27, Star27, Refuses27, Arrived27
};

Cue Help27(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only27(CueKind Kind, int Number = 0)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names27[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names27[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

Verdict Judge(double Clear, double Share)
{
	if (Clear < 0.04) { return Verdict::Slack; }
	return Share > 0.95 ? Verdict::Tight : Verdict::Right;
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
	Asked = 0;
	bFour = false;
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	switch (Next)
	{
	case Step::Gap: Tell({{1.6, K::Say, "M27_Eli_Hole", Step::Gap}, {0.9, K::Say, "M27_Priya_Pack", Step::Gap}}); break;
	case Step::Tags:
		Tell({{1.8, K::Say, "M27_Eli_Marks", Step::Tags}, {1.0, K::Say, "M27_Priya_Nobody", Step::Tags}, {1.6, K::Say, "M27_Eli_Smooth", Step::Tags}, {0.8, K::Say, "M27_Priya_Water", Step::Tags},
			{1.8, K::Say, "M27_Eli_Small", Step::Tags}, {1.0, K::Say, "M27_Priya_Yes", Step::Tags}});
		break;
	case Step::Signals:
		Tell({{1.2, K::Say, "M27_Priya_Head", Step::Signals}, {1.0, K::Say, "M27_Eli_Lamp", Step::Signals}, {0.8, K::Say, "M27_Priya_Whistle", Step::Signals}, {0.7, K::Say, "M27_Priya_Down", Step::Signals},
			{0.0, K::Asks, "", Step::Signals, 3}});
		break;
	case Step::Pitch: break;
	case Step::Bank: Out.push_back(Only27(K::SheComes)); break;
	case Step::Line:
		if (Has(Fetched27)) { Tell({{0.8, K::Shout, "M27_Priya_Lower", Step::Line}}); }
		else if (!Has(Hooked27)) { Tell({{0.8, K::Shout, "M27_Priya_Horn", Step::Line}}); }
		break;
	case Step::Over: Tell({{0.6, K::Say, "M27_Eli_Go", Step::Over}}); break;
	case Step::Fix: Tell({{0.8, K::Say, "M27_Eli_Over", Step::Fix}}); break;
	case Step::Camp: break;
	case Step::Lights: Tell({{1.2, K::Say, "M27_Priya_Lantern", Step::Lights}}); break;
	case Step::Done: Out.push_back(Only27(K::Done)); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	Misses = Tries = Tumbles = 0;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Gap: return In.bThrough;
	case Step::Tags: return In.bHead;
	case Step::Signals: return (Has(Agreed27) && bSilent) || In.Down > 1.0;
	case Step::Pitch: return In.bOffRope && bFour;
	case Step::Bank: return In.bSheIsDown && Has(Marks27) && Has(Staff27) && bSilent;
	case Step::Line: return In.bOnLine;
	case Step::Over: return In.bOver;
	case Step::Fix: return In.bSheIsOver;
	case Step::Camp: return In.Camp >= CampParts && Has(River27) && Has(Read27) && bSilent;
	case Step::Lights: return Has(All27) && bSilent && Quiet > T.Look;
	case Step::Done: return false;
	}
	return false;
}

// He has blown something. She answers what she has understood; that is all the talk there is down there.
void Mission::Hear(int Signal, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	if (Now == Step::Signals && Asked > 0)
	{
		const bool bRight = Signal == Asked;
		Asked = 0;
		if (bRight && Once(Third27)) { Tell({{0.4, K::Say, "M27_Priya_Off", Step::Signals}, {0.0, K::Asks, "", Step::Signals, 4}}); return; }
		if (bRight && Once(Off27)) { return; }
		Tell({{0.3, K::Say, "M27_Priya_Again", Step::Signals}, {0.0, K::Asks, "", Step::Signals, Has(Third27) ? 4 : 3}});
		return;
	}
	if (Now < Step::Pitch || Now > Step::Fix) { return; }
	if (Signal == 4 && Now == Step::Pitch && In.bOffRope) { bFour = true; }
	if (Signal == 4 && Now == Step::Fix)
	{
		// not on a spike that has nearly broken once
		if (In.bMoved) { bFour = true; }
		else
		{
			Out.push_back(Only27(K::Answers, 1));
			if (Once(Refuses27)) { Tell({{1.2, K::Say, "M27_Eli_Stop", Step::Fix}}); }
			return;
		}
	}
	Out.push_back(Only27(K::Answers, Signal));
}

void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	switch (Now)
	{
	case Step::Gap:
		if (In.bInGap && Once(Squeezed27)) { Tell({{1.0, K::Say, "M27_Eli_Tight", Step::Gap}, {0.8, K::Say, "M27_Priya_Stuck", Step::Gap}}); }
		break;
	case Step::Tags:
		if (In.Tag >= 1 && Once(One27)) { Tell({{0.5, K::Say, "M27_Eli_One", Step::Tags}, {0.8, K::Say, "M27_Priya_Round", Step::Tags}}); }
		if (In.Tag >= 1 && In.Seen >= 2 && Once(Two27))
		{
			Tell({{0.2, K::Say, "M27_Eli_Two", Step::Tags}, {0.7, K::Say, "M27_Priya_Station", Step::Tags}, {2.0, K::Say, "M27_Eli_Mud", Step::Tags}, {0.8, K::Say, "M27_Priya_Winter", Step::Tags}});
		}
		if (In.Tag >= 3 && Once(Three27)) { Tell({{0.8, K::Say, "M27_Eli_Who", Step::Tags}, {1.4, K::Say, "M27_Priya_Careful", Step::Tags}}); }
		if (In.Tag >= 4 && Once(Four27)) { Tell({{0.5, K::Say, "M27_Eli_Four", Step::Tags}, {2.2, K::Say, "M27_Priya_Slant", Step::Tags}}); }
		if (In.Tag >= 5 && Once(Noise27)) { Tell({{1.0, K::Say, "M27_Eli_Hear", Step::Tags}, {0.9, K::Say, "M27_Priya_Hear", Step::Tags}}); }
		break;
	case Step::Signals:
		if (Has(Off27) && Once(Agreed27)) { Tell({{0.4, K::Say, "M27_Priya_Good", Step::Signals}, {1.4, K::Say, "M27_Priya_Wall", Step::Signals}}); }
		break;
	case Step::Pitch:
		if (In.Down > 8.0 && Once(What27)) { Tell({{0.0, K::Say, "M27_Priya_Faint", Step::Pitch}, {0.8, K::Say, "M27_Eli_What", Step::Pitch}}); }
		if (In.Down > 14.0 && Once(Walls27)) { Tell({{0.6, K::Say, "M27_Eli_Walls", Step::Pitch}}); }
		if (In.Down > 30.0 && !In.bBolt && Once(Under27)) { Tell({{0.6, K::Say, "M27_Eli_Under", Step::Pitch}}); }
		if (In.Seen >= 6 && !In.bBolt && Once(Six27)) { Tell({{0.4, K::Say, "M27_Eli_Six", Step::Pitch}}); }
		if (In.bBolt && Once(Bolt27)) { Tell({{0.6, K::Say, "M27_Eli_Bolt", Step::Pitch}, {2.4, K::Say, "M27_Eli_Dry", Step::Pitch}}); }
		if (In.bRiver && Once(Wet27)) { Beats.clear(); Tell({{0.1, K::Say, "M27_Eli_Cold", Step::Pitch}}); }
		break;
	case Step::Bank:
		if (Clock > 6.0 && !In.bSheIsDown && Once(Star27)) { Tell({{0.0, K::Say, "M27_Eli_Star", Step::Bank}}); }
		if (In.bSheIsDown && Once(Arrived27)) { Tell({{0.9, K::Shout, "M27_Priya_NotHere", Step::Bank}}); }
		if (In.bTwigs && Has(Arrived27) && Once(Marks27))
		{
			Tell({{0.5, K::Shout, "M27_Eli_Twigs", Step::Bank}, {0.6, K::Shout, "M27_Priya_Where", Step::Bank}, {1.6, K::Shout, "M27_Eli_There", Step::Bank}, {0.6, K::Shout, "M27_Priya_Course", Step::Bank},
				{1.2, K::Shout, "M27_Priya_Staff", Step::Bank}});
		}
		if (In.bGauge && Has(Marks27) && Once(Staff27)) { Tell({{0.6, K::Shout, "M27_Eli_Staff", Step::Bank}}); }
		if (In.Seen >= 9 && Has(Arrived27) && Once(Nine27)) { Tell({{0.6, K::Shout, "M27_Eli_Nine", Step::Bank}, {0.8, K::Shout, "M27_Priya_Summer", Step::Bank}}); }
		break;
	case Step::Line:
		if (In.Missed > Misses && !In.bHooked)
		{
			static const char* const Miss27[] = {"M27_Eli_Short", "M27_Eli_Again", "M27_Eli_Nearly"};
			const int Which = (In.Missed - 1) % 6;
			Misses = In.Missed;
			if (Which < 3 && Beats.empty()) { Tell({{0.3, K::Say, Miss27[Which], Step::Line}}); }
		}
		if (In.bHooked && Once(Hooked27)) { Beats.clear(); Tell({{0.3, K::Shout, "M27_Eli_Got", Step::Line}, {0.7, K::Shout, "M27_Priya_Bag", Step::Line}}); }
		if (In.Tried > Tries)
		{
			Tries = In.Tried;
			Beats.clear();
			if (Once(Rule27)) { Tell({{0.4, K::Shout, "M27_Priya_Twice", Step::Line}}); }
			const Verdict V = Judge(In.Clear, In.Share);
			Tell({{0.6, K::Shout, V == Verdict::Slack ? "M27_Priya_Slack" : V == Verdict::Tight ? "M27_Priya_Tight" : "M27_Priya_Right", Step::Line}});
		}
		break;
	case Step::Over:
		if (In.NowShare > 0.86 && Once(Creaks27)) { Tell({{0.1, K::Say, "M27_Eli_Crack", Step::Over}}); }
		if (In.NowClear < 0.0 && !In.bBroken && Once(Boots27)) { Tell({{0.1, K::Say, "M27_Eli_Boots", Step::Over}}); }
		if ((In.bBroken || In.bStuck) && Once(Fetched27))
		{
			Beats.clear();
			++Tumbles;
			Out.push_back(Only27(K::SheHauls));
			Tell({{1.2, K::Shout, "M27_Priya_Got", Step::Over}});
			if (In.bBroken) { Tell({{1.6, K::Shout, "M27_Eli_Horn", Step::Over}}); }
		}
		break;
	case Step::Fix:
		if (In.bTurned && Once(Turned27)) { Tell({{0.5, K::Say, "M27_Eli_Turns", Step::Fix}}); }
		if (In.bThread && Once(Thread27)) { Tell({{0.5, K::Say, "M27_Eli_Thread", Step::Fix}}); }
		if (In.Good >= 1 && !In.bThread && Once(Holds27)) { Tell({{0.5, K::Say, "M27_Eli_Holds", Step::Fix}}); }
		if (In.bMoved && Once(Safe27)) { Tell({{0.7, K::Say, "M27_Eli_Safe", Step::Fix}}); }
		if (bFour && Once(SentOne)) { Out.push_back(Only27(K::SheSends, 1)); }
		if (bFour && In.Bags >= 1 && Once(SentTwo)) { Out.push_back(Only27(K::SheSends, 2)); }
		if (bFour && In.Bags >= BagsOver && Once(SheGoes27)) { Out.push_back(Only27(K::SheCrosses)); }
		break;
	case Step::Camp:
		if (Once(Socks27)) { Tell({{1.0, K::Shout, "M27_Priya_Washing", Step::Camp}}); }
		if (In.bQuiet && Once(Quiet27))
		{
			Tell({{1.6, K::Say, "M27_Eli_Quiet", Step::Camp}, {1.0, K::Say, "M27_Priya_Quiet", Step::Camp}, {1.8, K::Say, "M27_Priya_Sand", Step::Camp}, {1.2, K::Say, "M27_Priya_Socks", Step::Camp}});
		}
		if (In.bRead && Has(Quiet27) && Once(Read27)) { Tell({{0.6, K::Say, "M27_Eli_Read", Step::Camp}, {0.9, K::Say, "M27_Priya_Seven", Step::Camp}}); }
		if (In.Camp >= CampParts && Has(Quiet27) && Once(River27)) { Tell({{1.0, K::Say, "M27_Eli_Three", Step::Camp}, {1.2, K::Say, "M27_Priya_Name", Step::Camp}}); }
		break;
	case Step::Lights:
		if (In.Shone >= 1 && Once(Look27)) { Tell({{0.6, K::Say, "M27_Eli_Look", Step::Lights}}); }
		if (In.Shone >= 4 && Once(More27)) { Tell({{1.0, K::Say, "M27_Eli_More", Step::Lights}}); }
		if (In.Shone >= Enough && Once(All27))
		{
			Tell({{1.8, K::Say, "M27_Priya_Count", Step::Lights}, {2.4, K::Say, "M27_Eli_One2", Step::Lights}, {1.6, K::Say, "M27_Priya_Fours", Step::Lights}, {2.2, K::Say, "M27_Eli_Her", Step::Lights},
				{1.8, K::Say, "M27_Priya_Always", Step::Lights}, {2.0, K::Say, "M27_Eli_Fine", Step::Lights}, {2.6, K::Say, "M27_Priya_Fine", Step::Lights}});
		}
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
	C.Number = Beats.front().Number;
	Beats.erase(Beats.begin());
	if (C.Kind == CueKind::Asks) { Asked = C.Number; }
	Out.push_back(C);
	Quiet = 0.0;
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Gap: return Help27("Through the hole. Push the pack in front of you");
	case Step::Tags: return Help27(In.Tag < 1 ? "" : In.Seen <= In.Tag ? "Stand still and look round slowly. The next number shines back" : "Go to the number that shines");
	case Step::Signals: return Help27(Asked == 3 ? "Down" : Asked == 4 ? "Off the rope" : "");
	case Step::Pitch:
		if (In.bOffRope) { return Help27("Tell her that the rope is free"); }
		return Help27(In.Down < 0.5 ? "Onto the rope" : In.Down > 30.0 && !In.bBolt && In.Seen >= 6 ? "Push yourself off the wall and catch hold of the rib" : In.Down > 30.0 && !In.bBolt ? "Look for something on the wall" : "");
	case Step::Bank:
		if (!In.bSheIsDown) { return Help27(""); }
		return Help27(!In.bTwigs ? "Look up. See what the water has left there" : !In.bGauge ? "Put the staff into the crack at the water's edge" : "");
	case Step::Line: return Help27(!In.bHooked ? "Throw the loop over the spike" : In.Tried < 1 ? "Haul it tight, then send a bag out to the middle" : Judge(In.Clear, In.Share) == Verdict::Right ? "Clip on" : "Haul in, or let out, and try it again with the bag");
	case Step::Over: return Help27(In.bBroken || In.bStuck ? "" : "Hand over hand");
	case Step::Fix: return Help27(In.Good < 2 ? "Find two things here that hold" : !In.bMoved ? "Tie the line to them" : !bFour ? "Tell her that it is good" : "");
	case Step::Camp: return Help27(!In.bQuiet ? "Round the corner, out of the noise" : In.Camp < CampParts ? "Make camp" : !In.bRead ? "Read the staff from here" : "");
	case Step::Lights: return Help27(In.Shone < 1 ? "Shine your lamp across the river" : In.Shone < Enough ? "Follow them" : "");
	default: return Help27("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Gap, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	if (In.Signal > 0) { Hear(In.Signal, In, Out); }
	Listen(In, Out);
	if (Now == Step::Over && In.bBackOnBank && Has(Fetched27))
	{
		// from the beginning, a little wiser and a good deal colder
		Enter(Step::Line, Out);
		Told &= ~((1ull << Creaks27) | (1ull << Boots27) | (1ull << Fetched27) | (1ull << Hooked27));
		Misses = In.Missed;
	}
	else if (Now == Step::Over && Clock > 0.5 && !In.bOnLine && !In.bOver && !Has(Fetched27)) { Enter(Step::Line, Out); }     // he has thought better of it
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(In, Out);
	}
	if (Now == Step::Done || In.bBusy || (Asked == 0 && (!Beats.empty() || In.bSpoken))) { return Out; }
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
}  // namespace TD::Mission::River
