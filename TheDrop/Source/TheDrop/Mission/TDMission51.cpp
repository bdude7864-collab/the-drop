// THE DROP - mission 5.1 "First Official Line", see the header.
#include "TDMission51.h"

#include <algorithm>

namespace TD::Mission::First51
{
namespace
{
const char* const Names51[] = {"meet", "check", "over", "hold", "come", "shelf", "change", "up", "lamp", "lip", "done"};
enum Once51
{
	Bad51, Right51, All51, Both51, Colour51, Water51, Took51, Try51, Tried51, Run1, Run2, Held1, Held2, Sees51, Hint51, Going51, Down51, Here51, Said51, Begun51, Through51, Yours51,
	Far51, Dry51, Lamps51, Who51, Moss51, Coming51, Stopped51, Red51, Near51, Helmet51, Lost51, Went51, Form51, Gone51
};

// what is said to each of the five, when it is good and when it is not
const char* const Good51[] = {"M51_Eli_Legs", "M51_Eli_Waist", "M51_Eli_Chest", "M51_Eli_Helmet", "M51_Eli_Descender"};
const char* const Wrong51[] = {"M51_Eli_LegsBad", "M51_Eli_WaistBad", "M51_Eli_Chest", "M51_Eli_HelmetBad", "M51_Eli_GateBad"};
const char* const Word51[][2] = {{"M51_Eli_Breakfast", "M51_Callum_Breakfast"}, {"M51_Eli_Study", "M51_Callum_Study"}, {"M51_Eli_Rock", "M51_Callum_Rock"}, {"M51_Eli_Joyce", "M51_Callum_Joyce"}};

Cue Help51(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names51[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names51[I]) { return static_cast<Step>(I); }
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
void Mission::First(std::initializer_list<Beat> More) { Beats.insert(Beats.begin(), More.begin(), More.end()); }

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto At = [&Out](K Kind) { Cue C; C.Kind = Kind; Out.push_back(C); };
	switch (Next)
	{
	case Step::Meet:
		Tell({{2.0, K::There, "M51_Lena_Form", Step::Meet}, {1.0, K::There, "M51_Lena_Depth", Step::Meet}, {1.4, K::There, "M51_Callum_Book", Step::Meet}, {0.8, K::There, "M51_Theo_Book", Step::Meet}, {1.0, K::There, "M51_Callum_Book2", Step::Meet},
			{1.4, K::Say, "M51_Eli_Before", Step::Meet}, {0.8, K::There, "M51_Callum_Before", Step::Meet}, {1.8, K::There, "M51_Callum_Suit", Step::Meet}, {0.8, K::There, "M51_Theo_Suit", Step::Meet},
				{1.8, K::There, "M51_Theo_Check", Step::Meet}});
		break;
	case Step::Check: break;
	case Step::Over: break;
	case Step::Hold: Tell({{0.8, K::Say, "M51_Eli_Free", Step::Hold}, {1.0, K::Radio, "M51_Theo_Brake", Step::Hold}, {0.8, K::Radio, "M51_Theo_Brake2", Step::Hold}}); break;
	case Step::Come: break;
	case Step::Shelf: break;
	case Step::Change: Tell({{0.8, K::Say, "M51_Eli_Sun", Step::Change}, {0.8, K::Say, "M51_Eli_Six", Step::Change}, {0.8, K::There, "M51_Callum_Six", Step::Change}, {0.6, K::Say, "M51_Eli_SayStop", Step::Change}, {1.2, K::Moves, "", Step::Change}}); break;
	case Step::Up: At(K::Climbs); break;
	case Step::Lamp:
		Tell({{0.6, K::There, "M51_Callum_How", Step::Lamp}, {0.8, K::Say, "M51_Eli_Two", Step::Lamp}, {0.4, K::Light, "", Step::Lamp}, {1.2, K::There, "M51_Callum_Who", Step::Lamp}, {2.4, K::Say, "M51_Eli_Moss", Step::Lamp},
			{0.8, K::Radio, "M51_Moss_Two", Step::Lamp}});
		break;
	case Step::Lip:
		Tell({{2.5, K::There, "M51_Theo_Chips", Step::Lip}, {1.4, K::There, "M51_Callum_Did", Step::Lip}, {0.8, K::There, "M51_Theo_Sit", Step::Lip}, {3.5, K::There, "M51_Theo_On", Step::Lip}, {0.8, K::Say, "M51_Eli_Nobody", Step::Lip},
			{2.2, K::There, "M51_Theo_Form", Step::Lip}, {1.6, K::Tugs, "", Step::Lip}});
		break;
	case Step::Done: At(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	static const int Upto[] = {0, 0, Both51, Took51, Run1, Here51, Begun51, Far51, Who51, Went51, Gone51 + 1};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Words = Asked = Nothing = Touches = 0;
	FrozenFor = WhiteFor = Dark = FourIn = 0.0;
	Was = TD::Pupil::Does::Waits;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	using TD::Pupil::Does;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Meet: return bSilent && Clock > 3.0;
	case Step::Check: return Has(All51) && bSilent;
	case Step::Over: return In.bOnShelf && bSilent;
	case Step::Hold: return Has(Tried51) && bSilent;
	case Step::Come: return Has(Down51) && In.Does == Does::Stands && bSilent;
	case Step::Shelf: return Has(Said51) && bSilent && Quiet > 1.5;
	case Step::Change: return Has(Through51) && bSilent;
	case Step::Up: return In.Up >= SeenAt && Has(Lamps51) && bSilent;
	case Step::Lamp: return In.bOver;
	case Step::Lip: return Has(Gone51);
	case Step::Done: return false;
	}
	return false;
}

// Five places. One is wrong, and it is his to put right.
void Mission::Checks51(const Input& In)
{
	using K = CueKind;
	static const int Bits[] = {40, 41, 42, 43, 44};      // one for each of the five
	int Seen = 0;
	for (int I = 0; I < Checks; ++I)
	{
		Seen += In.bSeen[I] ? 1 : 0;
		if (!In.bSeen[I] || !Once(Bits[I])) { continue; }
		if (I != In.Fault) { Tell({{0.2, K::Say, Good51[I], Step::Check}}); continue; }
		(void)Once(Bad51);
		Tell({{0.6, K::Say, Wrong51[I], Step::Check}, {0.8, K::There, "M51_Callum_Bad", Step::Check}, {0.8, K::Say, "M51_Eli_Again", Step::Check}});
	}
	if (Has(Bad51) && In.bRight && Once(Right51)) { Tell({{0.4, K::There, "M51_Callum_There", Step::Check}, {0.8, K::Say, "M51_Eli_There", Step::Check}}); }
	if (In.bReady && FourIn <= 0.0 && !(Seen == Checks && In.bRight))
	{
		FourIn = 9.0;
		First({{0.0, K::There, Seen == Checks ? "M51_Theo_Still" : "M51_Theo_Four", Step::Check}});
	}
	if (Seen == Checks && Has(Right51) && Beats.empty() && !In.bSpoken && Once(All51))
	{
		Tell({{0.8, K::There, "M51_Theo_Found", Step::Check}, {1.2, K::Say, "M51_Eli_First", Step::Check}, {0.6, K::Say, "M51_Eli_Pull", Step::Check}, {1.0, K::There, "M51_Callum_Away", Step::Check}, {0.8, K::Say, "M51_Eli_Wont", Step::Check}});
	}
}

// He hangs there, and it is in the other one's hands.
void Mission::Comes51(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	using TD::Pupil::Does;
	if (In.Does == Does::Runs && Was != Does::Runs)
	{
		// what he calls while it gets away from him cannot wait until something else has been said
		Beats.clear();
		if (In.Runs <= 1) { (void)Once(Run1); } else { (void)Once(Run2); }
		Tell({{0.0, K::There, In.Runs <= 1 ? "M51_Callum_Fast" : "M51_Callum_Fast2", Step::Come}});
	}
	if (In.Does == Does::Held && Was == Does::Runs)
	{
		if (In.Runs <= 1 && Once(Held1)) { Tell({{0.8, K::There, "M51_Callum_Held", Step::Come}, {0.8, K::Say, "M51_Eli_Time", Step::Come}}); }
		if (In.Runs >= 2 && Once(Held2)) { Tell({{0.8, K::There, "M51_Callum_Hot", Step::Come}, {0.6, K::Say, "M51_Eli_Hot", Step::Come}}); }
	}
	if (In.Does == Does::Sat && Was != Does::Sat)
	{
		Beats.clear();
		Tell({{0.6, K::There, "M51_Callum_Sat", Step::Come}, {0.8, K::Radio, "M51_Theo_Again", Step::Come}, {0.8, K::Again, "", Step::Come}});
	}
	if (In.Does == Does::Frozen)
	{
		FrozenFor += Dt;
		if (Once(Sees51)) { Tell({{0.8, K::There, "M51_Callum_Sees", Step::Come}, {1.2, K::There, "M51_Callum_Cant", Step::Come}}); }
		if (FrozenFor > 9.0 && !In.bHelps && In.Words == 0 && Beats.empty() && !In.bSpoken && Once(Hint51)) { Tell({{0.2, K::Radio, "M51_Theo_Look", Step::Come}, {0.8, K::Radio, "M51_Theo_Say", Step::Come}}); }
		if (In.Words > Words && Beats.empty() && !In.bSpoken)
		{
			Words = In.Words;      // however often he has pressed it meanwhile: one question at a time, and none is left out
			const int Which = Asked++ % WordsKnown;
			Tell({{0.0, K::Say, Word51[Which][0], Step::Come}, {0.8, K::There, Word51[Which][1], Step::Come}});
		}
	}
	if (Was == Does::Frozen && In.Does == Does::Comes && Once(Going51))
	{
		// what he was asked he still answers; that he cannot do it he no longer has to say
		Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [](const Beat& B)
		{
			for (const auto& W : Word51) { if (B.Text == W[1]) { return false; } }
			return true;
		}), Beats.end());
		Tell({{0.6, K::There, "M51_Callum_Going", Step::Come}});
	}
	if (In.Does == Does::Stands && Once(Down51))
	{
		Beats.clear();
		Tell({{0.8, K::There, "M51_Callum_Down", Step::Come}, {0.6, K::Say, "M51_Eli_Down", Step::Come}, {0.8, K::There, "M51_Callum_Free", Step::Come}, {0.6, K::Radio, "M51_Theo_Louder", Step::Come}, {0.8, K::There, "M51_Callum_Free2", Step::Come}});
	}
	Was = In.Does;
	(void)Out;
}

// He says a move, and does it. What is said about it depends on whether it was right and whether anybody noticed.
void Mission::Moves51(const Input& In)
{
	using K = CueKind;
	using TD::Pupil::Move;
	using TD::Pupil::News;
	using TD::Pupil::Slip;
	switch (In.News)
	{
	case News::Begins:
	{
		(void)Once(Begun51);
		static const char* const Right[] = {"M51_Move_Tail", "M51_Move_Off", "M51_Move_Chest", "M51_Move_Hand", "M51_Move_Safety", "M51_Move_TailOut"};
		const char* Line = Right[static_cast<int>(In.Act.What)];
		if (In.Act.Wrong == Slip::Open) { Line = "M51_Move_ChestBad"; }
		if (In.Act.Wrong == Slip::Under) { Line = "M51_Move_HandBad"; }
		Beats.clear();
		Tell({{0.0, K::There, Line, Step::Change}});
		break;
	}
	case News::Caught:
	case News::Missed:
	{
		const bool bCaught = In.News == News::Caught;
		const char* Asks = "M51_Eli_Holds";
		const char* Sees = "M51_Callum_Nothing";
		if (In.Act.Wrong == Slip::Open) { Asks = "M51_Eli_Gate"; Sees = "M51_Callum_Gate"; }
		if (In.Act.Wrong == Slip::Under) { Asks = "M51_Eli_Which"; Sees = "M51_Callum_Which"; }
		Beats.clear();
		if (!bCaught) { Tell({{0.0, K::Say, "M51_Eli_Wait", Step::Change}}); }
		Tell({{bCaught ? 0.0 : 0.5, K::Say, Asks, Step::Change}, {0.6, K::There, Sees, Step::Change}});
		break;
	}
	case News::ForNothing:
		++Nothing;
		Beats.clear();
		if (Nothing <= 1) { Tell({{0.0, K::There, "M51_Callum_What", Step::Change}, {0.5, K::Say, "M51_Eli_Nothing", Step::Change}}); }
		else { Tell({{0.0, K::There, "M51_Callum_Which2", Step::Change}}); }
		break;
	case News::Yours:
		(void)Once(Yours51);
		Beats.clear();
		Tell({{0.0, K::There, "M51_Callum_Yours", Step::Change}});
		break;
	case News::Through:
		if (Once(Through51))
		{
			Beats.clear();
			if (Has(Yours51)) { Tell({{0.6, K::There, "M51_Callum_Watched", Step::Change}}); }
			else { Tell({{0.6, K::Say, "M51_Eli_AllSix", Step::Change}, {0.8, K::There, "M51_Callum_Still", Step::Change}}); }
		}
		break;
	default: break;
	}
}

// Nobody explains it. It comes when it sees white, it stands when it sees nothing, and it does not know what red is.
void Mission::Light51(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	(void)Out;
	const bool bAsked = !Has(Moss51) && Beats.empty() && !In.bSpoken && Clock > 4.0;
	if (bAsked) { (void)Once(Moss51); }
	WhiteFor = In.bWhite ? WhiteFor + Dt : 0.0;
	Dark = In.bWhite ? 0.0 : Dark + Dt;
	if (!Has(Moss51)) { return; }
	if (In.bTouched && Beats.empty())
	{
		++Touches;
		Tell({{0.0, K::Back, "", Step::Lamp}, {2.0, K::There, "M51_Callum_Lamp", Step::Lamp}});
		return;
	}
	if (In.bClimbing && Clock > 8.0 && Once(Coming51)) { Tell({{0.2, K::There, "M51_Callum_Coming", Step::Lamp}}); }
	if (Has(Coming51) && Dark > 1.2 && !In.bRed && Once(Stopped51)) { Tell({{0.2, K::Say, "M51_Eli_Stopped", Step::Lamp}, {0.8, K::There, "M51_Callum_Lamp", Step::Lamp}}); }
	if (In.bRed && Has(Coming51) && Once(Red51)) { Tell({{0.2, K::Say, "M51_Eli_Red", Step::Lamp}, {0.5, K::There, "M51_Callum_Red", Step::Lamp}}); }
	if (In.bClose && Once(Near51)) { First({{0.0, K::There, "M51_Callum_Near", Step::Lamp}}); }
	if (In.bClose && Has(Near51) && Beats.empty() && !In.bSpoken && Once(Helmet51)) { Tell({{1.0, K::There, "M51_Callum_Helmet", Step::Lamp}}); }
	if (In.bLost && Once(Lost51)) { Tell({{0.6, K::Say, "M51_Eli_Lost", Step::Lamp}, {0.6, K::There, "M51_Callum_Loud", Step::Lamp}}); }
}

void Mission::Listen(double Dt, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	using TD::Pupil::Does;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	FourIn = (std::max)(0.0, FourIn - Dt);
	switch (Now)
	{
	case Step::Check: Checks51(In); break;
	case Step::Over:
		if (In.Down > 6.0 && bSilent && Once(Both51)) { Tell({{0.4, K::Radio, "M51_Moss_Both", Step::Over}}); }
		if (In.Down > 15.0 && bSilent && Once(Colour51)) { Tell({{0.4, K::Say, "M51_Eli_Colour", Step::Over}, {0.8, K::Radio, "M51_Theo_Colour", Step::Over}, {0.6, K::Say, "M51_Eli_Colour2", Step::Over}}); }
		if (In.Down > 34.0 && bSilent && Once(Water51)) { Tell({{0.4, K::Radio, "M51_Lena_Water", Step::Over}, {0.8, K::Say, "M51_Eli_Water", Step::Over}, {0.8, K::Radio, "M51_Lena_Water2", Step::Over}}); }
		break;
	case Step::Hold:
		if (In.bHands && bSilent && Once(Took51)) { Tell({{0.6, K::There, "M51_Callum_Leans", Step::Hold}, {0.2, K::Goes, "", Step::Hold}}); }
		if (In.Does == Does::Tries && Once(Try51)) { Tell({{0.6, K::There, "M51_Callum_Try", Step::Hold}}); }
		if (Has(Try51) && In.Does == Does::Held && Once(Tried51)) { Beats.clear(); Tell({{0.6, K::There, "M51_Callum_Works", Step::Hold}, {0.6, K::Say, "M51_Eli_Works", Step::Hold}}); }
		Was = In.Does;
		break;
	case Step::Come: Comes51(Dt, In, Out); break;
	case Step::Shelf:
		if (bSilent && Clock > 1.0 && Once(Here51)) { Tell({{1.6, K::There, "M51_Callum_Here", Step::Shelf}}); }
		if (Has(Here51) && In.bWith && bSilent && Beats.empty() && Once(Said51))
		{
			Tell({{2.6, K::There, "M51_Callum_Green", Step::Shelf}, {1.8, K::Say, "M51_Eli_Green", Step::Shelf}, {2.2, K::There, "M51_Callum_Since", Step::Shelf}, {2.4, K::Say, "M51_Eli_Sofa", Step::Shelf}, {1.2, K::There, "M51_Callum_Sofa", Step::Shelf}});
		}
		break;
	case Step::Change: Moves51(In); break;
	case Step::Up:
		if (In.Up > 4.0 && bSilent && Once(Far51)) { Tell({{0.4, K::There, "M51_Callum_Far", Step::Up}, {0.6, K::Say, "M51_Eli_Far", Step::Up}}); }
		if (In.Up > 10.0 && bSilent && Once(Dry51))
		{
			Tell({{0.4, K::There, "M51_Callum_Rise", Step::Up}, {0.8, K::Say, "M51_Eli_Rise", Step::Up}, {1.4, K::There, "M51_Callum_Dry", Step::Up}, {1.6, K::Say, "M51_Eli_Dry", Step::Up}, {1.0, K::There, "M51_Callum_Dry2", Step::Up}});
		}
		if (In.Up > LampsAt && bSilent && Once(Lamps51)) { Tell({{0.2, K::Say, "M51_Eli_Lamps", Step::Up}}); }
		break;
	case Step::Lamp: Light51(Dt, In, Out); break;
	case Step::Lip:
		// after the tugs nobody says anything any more
		if (Beats.empty() && !In.bSpoken && Clock > 5.0 && Quiet > 4.0) { (void)Once(Gone51); }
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
	Beats.erase(Beats.begin());
	Out.push_back(C);
	Quiet = 0.0;
}

Cue Mission::Help(const Input& In) const
{
	using TD::Pupil::Does;
	switch (Now)
	{
	case Step::Check:
		if (Has(Bad51) && !Has(Right51)) { return Help51("Watch him do it again"); }
		return Help51(Has(All51) ? "" : "Look him over: legs, waist, chest, helmet, descender");
	case Step::Over: if (In.Down > 54.0) { return Help51(In.bOnShelf ? "" : "Off the rope: [X]", "Off the rope: hold (X)"); }
		return Help51("Onto the rope: [R]. Down to the shelf: hold [E]", "Onto the rope: hold (X). Down to the shelf: LT");
	case Step::Hold:
		if (!In.bHands) { return Help51("Take hold of his rope"); }
		return Help51(Has(Try51) && !Has(Tried51) ? "Hold [E]: the rope is tight, and he stops" : "", "Hold (X): the rope is tight, and he stops");
	case Step::Come:
		if (In.Does == Does::Frozen) { return Help51(FrozenFor > 14.0 ? "Your lamp on the rock beside him, not in his face. Talk to him: [H]" : "", "Your lamp on the rock beside him, not in his face. Talk to him: hold D-pad left"); }
		if (!In.bHands) { return Help51("Take hold of his rope"); }
		return Help51("Feel how fast he goes. Hold [E] to stop him, let go and he comes", "Feel how fast he goes. Hold (X) to stop him, let go and he comes");
	case Step::Shelf: return Help51(In.bWith || !Has(Here51) ? "" : "Over to him");
	case Step::Change:
		if (!In.bWith) { return Help51("Over to him"); }
		return Help51(Has(Yours51) ? "Do it for him" : Has(Begun51) ? "" : "Hands off. If something is wrong, say so before he has done it: [E]", Has(Yours51) || Has(Begun51) ? "" : "Hands off. If something is wrong, say so before he has done it: (X)");
	case Step::Up: return Help51(In.Up < 1.0 ? "He goes first. After him on your ascenders: hold [F]" : In.Apart < -1.0 ? "Stay under him" : "", In.Up < 1.0 ? "He goes first. After him on your ascenders: hold RT" : "");
	case Step::Lamp: return Help51(In.Up >= 56.0 && In.Apart > 1.0 ? "Over the edge: [B], and off the rope: [X]" : "", "Over the edge: (RB), and off the rope: hold (X)");
	default: return Help51("");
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
	Speak(Dt, In, Out);
	Listen(Dt, In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out);
		Listen(0.0, In, Out);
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
}  // namespace TD::Mission::First51
