// THE DROP - mission 2.6 "Flood Pulse", see the header.
#include "TDMission26.h"

#include <algorithm>
#include <cstddef>

namespace TD::Mission::FloodPulse
{
namespace
{
const char* const Names26[] = {"foot", "marks", "signs", "up", "rise", "wait", "down", "done"};
const char* const Scenes26[] = {"lamps", "cold", "second", "candle", "mother", "dark", "sleep", "none"};
enum Once26
{
	Lines26, Packet26, Scratch26, AllRead, Wet26, FirstBag, SecondBag, LeaveIt, HerHand, PumpGoes, BenchGoes, NineFoot, HebdenGoes, Stops26, LampsOut, InTheDark, Together26, Louder, HighUp, OverBoots, Holds26,
	Chalked, CandleLit, Drunk, Asks26, Woken, OneFoot, GantrySeen, HeadingSeen
};

struct Knot { double X, Y; };

// between the knots it goes gently, not in corners
template <std::size_t N>
double Along26(const Knot (&K)[N], double X)
{
	if (X <= K[0].X) { return K[0].Y; }
	for (std::size_t I = 1; I < N; ++I)
	{
		if (X > K[I].X) { continue; }
		const double A = (X - K[I - 1].X) / (K[I].X - K[I - 1].X);
		return K[I - 1].Y + (K[I].Y - K[I - 1].Y) * A;
	}
	return K[N - 1].Y;
}

Cue Help26(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only(CueKind Kind, double Number = 0.0)
{
	Cue C;
	C.Kind = Kind;
	C.Number = Number;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names26[static_cast<int>(S)]; }
const char* SceneName(Scene S) { return Scenes26[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names26[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

Scene SceneFromName(const std::string& Name)
{
	for (int I = 0; I < static_cast<int>(Scene::Count); ++I)
	{
		if (Name == Scenes26[I]) { return static_cast<Scene>(I); }
	}
	return Scene::Count;
}

int HourOf(Scene S)
{
	static const int Hours[] = {1, 2, 3, 5, 6, 7, 8, 9};
	return Hours[static_cast<int>(S)];
}

double LevelAfter(double Seconds)
{
	static const Knot K[] = {{96.0, -0.02}, {107.0, 0.12}, {122.0, 0.50}, {145.0, 1.30}, {174.0, 2.35}, {217.0, 3.00}, {257.0, 3.32}, {287.0, FirstCrest}};
	return Seconds < 96.0 ? -1.0 : Along26(K, Seconds);
}

double CurrentAfter(double Seconds)
{
	static const Knot K[] = {{92.0, 0.0}, {102.0, 1.5}, {162.0, 1.3}, {227.0, 0.5}, {292.0, 0.08}};
	return Along26(K, Seconds);
}

double LevelInHour(double Hour)
{
	static const Knot K[] = {{0.0, FirstCrest}, {1.0, 3.36}, {2.0, 3.15}, {2.7, 3.10}, {3.0, 3.50}, {3.2, SecondCrest}, {4.0, 3.90}, {5.0, 3.72}, {6.0, 3.30}, {7.0, 2.60}, {8.0, 1.40}, {9.0, 0.22}};
	return Along26(K, Hour);
}

double SecondPulse(double Seconds)
{
	static const Knot K[] = {{0.0, 3.30}, {8.0, 3.38}, {20.0, 3.62}, {36.0, 3.84}, {52.0, 3.93}, {66.0, SecondCrest}};
	return Along26(K, Seconds);
}

Footing FootingIn(double Depth, double Current)
{
	if (Depth <= 0.05) { return Footing::Dry; }
	// deep and slow one can stand in, shallow and fast too; what counts is the two of them together
	const double Pull = Depth * Current;
	if (Depth > 1.25 || (Depth > 0.75 && Pull > 0.95)) { return Footing::Taken; }
	return Pull > 0.45 ? Footing::Pushed : Footing::Wades;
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
	case Step::Foot:
		Tell({{1.6, K::Say, "M26_Eli_Off", Step::Foot}, {1.0, K::Say, "M26_Priya_Joyce", Step::Foot}, {0.8, K::Say, "M26_Eli_Joyce", Step::Foot}, {3.2, K::Say, "M26_Priya_Used", Step::Foot},
			{1.0, K::Say, "M26_Priya_Drain", Step::Foot}});
		break;
	case Step::Marks: Tell({{1.4, K::Say, "M26_Priya_House", Step::Marks}, {1.0, K::Say, "M26_Priya_Read", Step::Marks}}); break;
	case Step::Signs:
		Beats.clear();
		Out.push_back(Only(K::Flood));
		Tell({{1.8, K::Say, "M26_Eli_Rain", Step::Signs}, {0.7, K::Say, "M26_Priya_Rain", Step::Signs}, {1.6, K::Say, "M26_Eli_Ears", Step::Signs}, {0.5, K::Say, "M26_Priya_Air", Step::Signs}});
		break;
	case Step::Up:
		Tell({{0.2, K::Say, "M26_Priya_Winze", Step::Up}, {0.3, K::SheGoes, "", Step::Up}, {0.3, K::Say, Has(AllRead) ? "M26_Priya_Up" : "M26_Priya_Look", Step::Up}});
		break;
	case Step::Rise: break;
	case Step::Wait: Begin(Scene::Lamps, Out); break;
	case Step::Down:
		Out.push_back(Only(K::HerLamp, 1.0));
		break;
	case Step::Done: Out.push_back(Only(K::Done)); break;
	}
}

void Mission::Begin(Scene S, std::vector<Cue>& Out)
{
	using K = CueKind;
	At = S;
	Clock = Quiet = Dark = 0.0;
	Asked = -1.0;
	HelpIn = 0.8;
	HelpFor.clear();
	Beats.clear();
	Out.push_back(Only(K::Hour, HourOf(S)));
	const Step W = Step::Wait;
	switch (S)
	{
	case Scene::Lamps: Tell({{2.4, K::Say, "M26_Priya_Lamps", W}}); break;
	case Scene::Cold: Out.push_back(Only(K::HerLamp, 1.0)); Tell({{2.2, K::Say, "M26_Eli_Teeth", W}}); break;
	case Scene::Second:
		Out.push_back(Only(K::Noise));
		Tell({{2.6, K::Say, "M26_Eli_Louder", W}, {0.4, K::HerLamp, "", W, 1.0}, {0.2, K::Say, "M26_Priya_Light", W}});
		break;
	case Scene::Candle: Out.push_back(Only(K::HerLamp, 1.0)); Tell({{2.0, K::Say, "M26_Priya_Lower", W}, {0.8, K::Say, "M26_Eli_Lower", W}, {0.6, K::Say, "M26_Priya_Enough", W}}); break;
	case Scene::Mother: Out.push_back(Only(K::HerLamp, 0.0)); Tell({{4.5, K::Say, "M26_Priya_Before", W}, {0.0, K::Ask, "", W, 0.0}}); break;
	case Scene::Dark: Out.push_back(Only(K::HerLamp, 0.0)); Tell({{6.0, K::Say, "M26_Eli_Out", W}, {4.5, K::Say, "M26_Priya_Know", W}, {0.0, K::Ask, "", W, 1.0}}); break;
	case Scene::Sleep: Tell({{2.5, K::Say, "M26_Priya_Sleep", W}, {1.2, K::Say, "M26_Eli_Sleep", W}, {1.4, K::Sleep, "", W}}); break;
	case Scene::Count: break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next, Scene S)
{
	std::vector<Cue> Out;
	Beats.clear();
	bStarted = true;
	Told = 0;
	Asked = -1.0;
	for (bool& A : Answered) { A = false; }
	if (Next > Step::Marks) { Told |= 1ull << AllRead; }
	Enter(Next, Out);
	if (Next == Step::Wait && S != Scene::Lamps && S != Scene::Count)
	{
		Out.clear();
		Begin(S, Out);
	}
	return Out;
}

bool Mission::SceneIsDone(const Input& In) const
{
	if (!Beats.empty() || In.bSpoken || IsAsked()) { return false; }
	switch (At)
	{
	case Scene::Lamps: return Has(InTheDark) && Quiet > 5.0;
	case Scene::Cold: return Has(Together26) && Quiet > 4.0;
	case Scene::Second: return Has(Holds26) && Quiet > 3.0;
	case Scene::Candle: return Has(Chalked) && (Has(Drunk) || !In.bCamp) && Quiet > 4.0;
	case Scene::Mother:
	case Scene::Dark: return Has(Asks26) && Quiet > 5.0;
	case Scene::Sleep: return Has(Woken) && Quiet > 3.0;
	case Scene::Count: break;
	}
	return true;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Foot: return In.bInHouse;
	case Step::Marks: return (Has(AllRead) && bSilent && Quiet > 3.5) || Clock > T.Patience;
	case Step::Signs: return Clock > T.FirstSigns && !In.bSpoken;
	case Step::Up: return In.bHeIsUp;
	case Step::Rise: return Has(Stops26) && bSilent && Quiet > 4.0;
	case Step::Wait: return At == Scene::Sleep && SceneIsDone(In);
	case Step::Down: return Has(HeadingSeen) && bSilent && Clock > 3.0 && Quiet >= T.Look;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In)
{
	using K = CueKind;
	const Step M = Step::Marks, U = Step::Up, R = Step::Rise;
	switch (Now)
	{
	case Step::Marks:
		if (In.bLines && Once(Lines26)) { Tell({{0.6, K::Say, "M26_Eli_Lines", M}, {0.6, K::Say, "M26_Priya_Lines", M}}); }
		if (In.bPacket && Once(Packet26)) { Tell({{0.6, K::Say, "M26_Eli_Packet", M}, {0.7, K::Say, "M26_Priya_Packet", M}, {1.6, K::Say, "M26_Eli_Floated", M}}); }
		if (In.bScratch && Once(Scratch26)) { Tell({{0.6, K::Say, "M26_Eli_Scratch", M}, {0.8, K::Say, "M26_Priya_Scratch", M}, {1.4, K::Say, "M26_Eli_Hole", M}}); }
		if (In.bLines && In.bPacket && In.bScratch && Once(AllRead)) { Tell({{1.0, K::Say, "M26_Priya_Sit", M}}); }
		break;
	case Step::Up:
		if (In.Handed >= 1 && Once(FirstBag)) { Tell({{0.4, K::Say, In.bCamp ? "M26_Priya_Camp" : "M26_Priya_Rope", U}}); }
		if (In.Handed >= 2 && Once(SecondBag)) { Tell({{0.3, K::Say, "M26_Priya_Both", U}}); }
		if (In.bInWater && Once(Wet26)) { Beats.clear(); Tell({{0.1, K::Say, "M26_Eli_Cold", U}, {0.3, K::Say, "M26_Priya_Leave", U}}); }
		break;
	case Step::Rise:
		if (Once(HerHand)) { Tell({{0.6, K::Say, "M26_Priya_Got", R}}); }
		if (In.Level > 1.45 && Once(PumpGoes)) { Tell({{0.5, K::Say, "M26_Eli_Pump", R}}); }
		if (In.bGantryGone && Once(BenchGoes)) { Tell({{1.2, K::Say, "M26_Eli_Bench", R}, {0.9, K::Say, "M26_Priya_Bench", R}}); }
		if (In.Level > 3.05 && Once(NineFoot)) { Tell({{0.6, K::Say, "M26_Eli_Ten", R}}); }
		if (In.Level > Scratch - 0.02 && Once(HebdenGoes)) { Tell({{0.8, K::Say, "M26_Priya_Hebden", R}}); }
		if (In.Level > FirstCrest - 0.004 && Once(Stops26))
		{
			Tell({{3.5, K::Say, "M26_Eli_Stopped", R}, {1.2, K::Say, "M26_Priya_Thinking", R}, {1.6, K::Say, "M26_Eli_Long", R}, {0.8, K::Say, "M26_Priya_Nine", R}});
		}
		break;
	case Step::Down:
		if (In.bLamp && Once(OneFoot)) { Tell({{1.4, K::Say, "M26_Eli_Foot", Step::Down}}); }
		if (In.bIsDown && Once(GantrySeen)) { Tell({{0.8, K::Say, "M26_Eli_New", Step::Down}, {1.2, K::Say, "M26_Priya_Wind", Step::Down}}); }
		if (In.bOpening && Once(HeadingSeen))
		{
			Tell({{1.2, K::Say, "M26_Eli_Shut", Step::Down}, {1.0, K::Say, "M26_Priya_Wanted", Step::Down}, {2.4, K::Say, "M26_Eli_Still", Step::Down}, {1.0, K::Say, "M26_Priya_River", Step::Down},
				{2.2, K::Say, "M26_Priya_Look2", Step::Down}, {1.4, K::Say, "M26_Eli_Look2", Step::Down}});
		}
		break;
	default: break;
	}
}

// What a scene of the wait is about, from one moment to the next.
void Mission::InScene(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	const Step W = Step::Wait;
	const bool bIdle = Beats.empty() && !In.bSpoken;
	switch (At)
	{
	case Scene::Lamps:
		if (In.bLamp || !bIdle) { Dark = 0.0; break; }
		if (Once(LampsOut)) { Out.push_back(Only(K::HerLamp, 0.0)); }
		Dark += Dt;
		if (Dark > T.Darkness && Once(InTheDark))
		{
			Tell({{0.0, K::Say, "M26_Priya_Dark", W}, {3.0, K::Say, "M26_Eli_Hand", W}, {0.9, K::Say, "M26_Priya_Hand", W}});
		}
		break;
	case Scene::Cold:
		if (In.bTogether && Once(Together26))
		{
			if (In.bCamp) { Tell({{1.4, K::Say, "M26_Eli_Foil", W}, {2.6, K::Say, "M26_Priya_Foil", W}, {0.8, K::HerLamp, "", W, 0.0}}); }
			else { Tell({{1.4, K::Say, "M26_Priya_Physics", W}, {2.6, K::Say, "M26_Eli_Physics", W}, {0.8, K::HerLamp, "", W, 0.0}}); }
		}
		break;
	case Scene::Second:
		if (In.Level > 3.55 && Once(Louder)) { Tell({{0.3, K::Say, "M26_Eli_Two", W}, {0.4, K::Say, "M26_Priya_Lake", W}}); }
		if (In.bBagHigh && Once(HighUp)) { Tell({{0.4, K::Say, "M26_Priya_Stand", W}}); }
		if (In.Level > LoftFloor && Once(OverBoots)) { Tell({{0.6, K::Say, "M26_Eli_Boots", W}, {0.5, K::Say, "M26_Priya_Anything", W}, {0.0, K::Ask, "", W, 2.0}}); }
		if (Has(OverBoots) && Which == 2 && !IsAsked() && bIdle && Clock > 66.0 + T.Holds && Once(Holds26)) { Tell({{1.0, K::Say, "M26_Priya_Holds", W}, {3.5, K::Say, "M26_Eli_Holds", W}}); }
		break;
	case Scene::Candle:
		if (In.bChalk && Once(Chalked)) { Tell({{0.5, K::Say, "M26_Eli_Chalk", W}}); }
		if (In.bCandle && Once(CandleLit)) { Out.push_back(Only(K::HerLamp, 0.0)); Tell({{1.6, K::Say, "M26_Priya_Stub", W}, {0.9, K::Say, "M26_Eli_Stub", W}}); }
		if (In.bHot && Once(Drunk)) { Tell({{1.2, K::Say, "M26_Priya_Tin", W}, {1.6, K::Say, "M26_Eli_Tin", W}}); }
		break;
	case Scene::Sleep:
		// Sleep has been said and done when nothing is left to say
		if (!bIdle || Has(Woken)) { break; }
		Dark += Dt;
		if (Dark > T.Slept && Once(Woken))
		{
			Out.push_back(Only(K::Wake));
			Tell({{1.0, K::Say, "M26_Priya_Listen", W}, {3.5, K::Say, "M26_Eli_Listen", W}, {1.6, K::Say, "M26_Priya_No", W}});
		}
		break;
	default: break;
	}
}

// Somebody has asked him something. He can answer, or leave it. Neither is wrong.
void Mission::Question(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	const Step W = Step::Wait;
	if (!IsAsked()) { return; }
	if (In.bAnswers)
	{
		Asked = -1.0;
		Answered[Which] = true;
		Out.push_back(Only(K::NoAnswer));
		Once(Asks26);
		if (Which == 0)
		{
			Tell({{0.8, K::Say, "M26_Eli_Mum", W}, {2.0, K::Say, "M26_Eli_Bath", W}, {1.4, K::Say, "M26_Priya_Film", W}, {1.6, K::Say, "M26_Eli_Film", W}, {3.0, K::Say, "M26_Eli_Up", W}});
		}
		else if (Which == 1)
		{
			Tell({{0.8, K::Say, "M26_Eli_Wall", W}, {2.4, K::Say, "M26_Priya_Hope", W}, {1.8, K::Say, "M26_Priya_Number", W}, {1.6, K::Say, "M26_Eli_And", W}, {2.6, K::Say, "M26_Priya_Cross", W}});
		}
		else { Tell({{0.4, K::Say, "M26_Eli_Beans", W}, {1.0, K::Say, "M26_Priya_Under", W}, {0.8, K::Say, "M26_Eli_Under", W}}); }
		return;
	}
	if (In.bSpoken) { return; }
	Asked -= Dt;
	if (Asked > 0.0) { return; }
	Asked = -1.0;
	Out.push_back(Only(K::NoAnswer));
	Once(Asks26);
	if (Which == 0) { Tell({{0.0, K::Say, "M26_Priya_Fill", W}}); }
	else if (Which == 1) { Tell({{0.0, K::Say, "M26_Priya_Loud", W}, {2.2, K::Say, "M26_Eli_Loud", W}}); }
	else { Tell({{0.0, K::Say, "M26_Priya_Counts", W}}); }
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
	if (C.Kind == CueKind::Ask)
	{
		Which = static_cast<int>(C.Number);
		Asked = T.Answer;
		Told &= ~(1ull << Asks26);
	}
	Out.push_back(C);
	Quiet = 0.0;
}

Cue Mission::Help(const Input& In) const
{
	switch (Now)
	{
	case Step::Foot: return Help26("Leave the bags by the rope. Follow the rails");
	case Step::Marks:
		return Help26(!In.bLines ? "The water has been here. See how high" : !In.bPacket ? "See what it has left on the pipe, over the bench" : !In.bScratch ? "Look at the board with the numbers" : "");
	case Step::Up: return Help26(In.Handed < 2 && !In.bInWater ? "Hand her up what you can carry. Then up the ladder" : "Up the ladder");
	case Step::Wait:
		switch (At)
		{
		case Scene::Lamps: return Help26(In.bLamp ? "Turn your lamp off" : "");
		case Scene::Cold: return Help26(In.bTogether ? "" : In.bCamp ? "Get into the foil bag with her" : "Sit down with your back to hers");
		case Scene::Second: return Help26(!In.bLamp ? "Your lamp" : !In.bBagHigh && In.Level > 3.5 ? "Hang the bags on the pipe" : "");
		case Scene::Candle: return Help26(!In.bChalk ? "Draw a line where the water stands" : !In.bCamp ? "" : !In.bCandle ? "Light the stub" : !In.bHot ? "Warm some water" : "");
		default: return Help26("");
		}
	case Step::Down: return Help26(!In.bLamp ? "Your lamp" : !In.bIsDown ? "Down the ladder" : !In.bOpening ? "Find out where the wind comes from" : "");
	default: return Help26("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Foot, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(In);
	if (Now == Step::Wait)
	{
		InScene(Dt, In, Out);
		Question(Dt, In, Out);
		if (At != Scene::Sleep && SceneIsDone(In)) { Begin(static_cast<Scene>(static_cast<int>(At) + 1), Out); }
	}
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(In);
	}
	// with the water at the door the help text does not wait for anybody to finish a sentence
	const bool bHurry = Now == Step::Up || (Now == Step::Wait && At == Scene::Second);
	if (Now == Step::Done || IsAsked() || (!bHurry && (In.bBusy || !Beats.empty() || In.bSpoken))) { return Out; }
	const Cue C = Help(In);
	if (C.Text != HelpFor)
	{
		HelpFor = C.Text;
		HelpIn = (std::min)(HelpIn, bHurry ? 0.6 : T.StartDelay);
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0 && !C.Text.empty())
	{
		HelpIn = bHurry ? 15.0 : T.RemindEvery;
		Out.push_back(C);
	}
	return Out;
}
}  // namespace TD::Mission::FloodPulse
