// THE DROP - mission 4.6 "Daylight", see the header.
#include "TDMission46.h"

#include <algorithm>

namespace TD::Mission::Day46
{
using Daylight::Ending;
using Daylight::Proof;

namespace
{
const char* const Names46[] = {"comes", "things", "stairs", "asks", "finding", "march", "edge", "bolt", "clip", "lamp", "night", "done"};
enum Once46 { Began46 = 0, Laid46, Stairs46, Rang46, Found46, News46, Edge46, Bolt46, Clip46, Lamp46, Night46, Page46, Ring46, Plate46, Bolted46, Clipped46 };
constexpr int Three46 = 3;                                                  // the page, the core and the plate come before the box
}  // namespace

const char* StepName(Step S) { return Names46[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names46[I]) { return static_cast<Step>(I); }
	}
	return Step::Done;
}

bool IsEdge(Step S) { return S >= Step::March; }

bool Mission::Once(int Bit)
{
	if (Has(Bit)) { return false; }
	Told |= 1ull << Bit;
	return true;
}

void Mission::Tell(std::initializer_list<Beat> More) { Beats.insert(Beats.end(), More.begin(), More.end()); }

bool Mission::MayPut(Proof P) const
{
	if (Now != Step::Things || !Pack.Has(P) || IsDown(P) || !Beats.empty()) { return false; }
	if (P != Proof::Record) { return true; }
	for (int I = 0; I < Three46; ++I) { if (Pack.Has(static_cast<Proof>(I)) && !IsDown(static_cast<Proof>(I))) { return false; } }
	return true;
}

// What is said about a thing when it lies there; short, and never by the one who has put it down.
void Mission::Puts(Proof P)
{
	using K = CueKind;
	Down |= 1 << static_cast<int>(P);
	const Step U = Step::Things;
	switch (P)
	{
	case Proof::Page:
		Tell({{0.8, K::There, "M46_Lyle_Page", U}, {1.2, K::There, "M46_Lyle_Harker", U}, {1.0, K::There, "M46_Lyle_Clerk", U}, {1.8, K::There, "M46_Carrick_Old", U}, {0.6, K::There, "M46_Lyle_Desk", U}});
		break;
	case Proof::Ring:
		Tell({{0.8, K::There, "M46_Lyle_Core", U}, {0.6, K::There, "M46_Priya_Core", U}, {0.8, K::There, "M46_Lyle_Lines", U}, {0.5, K::There, "M46_Lena_Lines", U}, {0.8, K::There, "M46_Carrick_Stone", U}, {0.4, K::There, "M46_Priya_Stone", U}});
		break;
	case Proof::Plate:
		Tell({{0.6, K::There, "M46_Ruiz_Drive", U}, {1.4, K::There, "M46_Lyle_Two", U}, {0.5, K::There, "M46_Lena_Plate", U}, {0.9, K::There, "M46_Lyle_Plate", U}, {2.2, K::There, "M46_Carrick_Where", U}, {0.4, K::There, "M46_Ruiz_You", U}});
		break;
	case Proof::Record: Tell({{0.8, K::There, "M46_Lyle_Lunch", U}, {0.5, K::Say, "M46_Eli_Lunch", U}}); break;
	case Proof::Count: break;
	}
}

void Mission::Misses(Proof P)
{
	using K = CueKind;
	const Step U = Step::Things;
	Missed |= 1 << static_cast<int>(P);
	if (P == Proof::Page) { Tell({{1.4, K::Shows, "page", U}, {0.4, K::There, "M46_Lyle_NoPage", U}, {0.7, K::Say, "M46_Eli_NoPage", U}, {0.6, K::There, "M46_Lyle_ReadIt", U}}); }
	else if (P == Proof::Ring) { Tell({{1.4, K::Shows, "ring", U}, {0.4, K::There, "M46_Lyle_NoCore", U}, {0.7, K::Say, "M46_Eli_NoCore", U}, {0.6, K::There, "M46_Lyle_Fetch", U}}); }
	else if (P == Proof::Plate) { Tell({{1.4, K::Shows, "plate", U}, {0.4, K::There, "M46_Lyle_Whose", U}, {0.6, K::There, "M46_Lena_NoPlate", U}, {0.5, K::There, "M46_Carrick_Word", U}, {0.7, K::There, "M46_Lyle_Word", U}}); }
}

void Mission::Enter(Step Next, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	const auto Do = [&Out](K Kind, const std::string& Text = "") { Cue C; C.Kind = Kind; C.Text = Text; Out.push_back(C); };
	const Ending E = Pack.Which();
	switch (Next)
	{
	case Step::Comes:
		Do(K::Card, "NINE DAYS LATER");
		Tell({{5.6, K::There, "M46_Lyle_Court", Step::Comes}, {0.9, K::There, "M46_Carrick_Half", Step::Comes}, {0.8, K::There, "M46_Lyle_Need", Step::Comes}, {1.0, K::There, "M46_Lyle_One", Step::Comes}});
		break;
	case Step::Things: break;
	case Step::Stairs:
		Tell({{0.8, K::There, "M46_Lena_Every", Step::Stairs}, {1.4, K::There, "M46_Lyle_Stairs", Step::Stairs}, {0.6, K::There, Pack.bRing ? "M46_Lena_Beside" : "M46_Lena_Oil", Step::Stairs}, {1.0, K::There, "M46_Theo_Where", Step::Stairs},
			{1.8, K::There, "M46_Lyle_Stop", Step::Stairs}, {0.6, K::There, "M46_Lena_Nine", Step::Stairs}});
		break;
	case Step::Asks:
		Tell({{1.6, K::Looks, "Carrick", Step::Asks}, {0.4, K::There, "M46_Lyle_Asks", Step::Asks}, {4.2, K::There, "M46_Carrick_Ring", Step::Asks}, {0.7, K::There, "M46_Lyle_Signal", Step::Asks}, {0.6, K::Rings, "", Step::Asks}});
		break;
	case Step::Finding:
		if (E == Ending::Charged) { Tell({{2.4, K::There, "M46_Ruiz_Two", Step::Finding}, {1.6, K::There, "M46_Lyle_Form", Step::Finding}, {0.5, K::There, "M46_Priya_Form", Step::Finding}}); }
		else if (E == Ending::Sued) { Tell({{2.4, K::There, "M46_Lyle_Grout", Step::Finding}, {0.6, K::There, "M46_Ruiz_Rest", Step::Finding}, {0.7, K::There, "M46_Lyle_Longer", Step::Finding}}); }
		else { Tell({{2.4, K::There, "M46_Lyle_Weeks", Step::Finding}, {0.8, K::There, "M46_Lena_Weeks", Step::Finding}, {1.0, K::There, "M46_Theo_Lena", Step::Finding}}); }
		if (Pack.bNames) { Tell({{1.8, K::There, "M46_Lyle_Names", Step::Finding}}); }
		Tell({{2.2, K::Next, "", Step::Finding}});
		break;
	case Step::March:
		Do(K::Card, E == Ending::Delayed ? "SIX WEEKS LATER" : "MARCH");
		if (E == Ending::Charged) { Tell({{5.4, K::Radio, "M46_Hana_Charged", Step::Edge}, {0.8, K::Radio, "M46_Hana_Cave", Step::Edge}, {0.9, K::There, "M46_Okafor_Tea", Step::Edge}}); }
		else if (E == Ending::Sued) { Tell({{5.4, K::Radio, "M46_Hana_Sued", Step::Edge}, {0.8, K::Radio, "M46_Hana_Fill", Step::Edge}, {0.9, K::There, "M46_Okafor_Paper", Step::Edge}}); }
		else { Tell({{5.4, K::Radio, "M46_Hana_Monday", Step::Edge}, {0.8, K::Radio, "M46_Hana_Understood", Step::Edge}}); }
		break;
	case Step::Edge: break;
	case Step::Bolt:
		if (E == Ending::Charged) { Tell({{0.8, K::There, "M46_Lena_Official", Step::Bolt}, {0.6, K::Say, "M46_Eli_Depth", Step::Bolt}, {0.7, K::There, "M46_Lena_Depth", Step::Bolt}, {0.9, K::There, "M46_Theo_Chair", Step::Bolt}, {0.4, K::Bolt, "", Step::Bolt}}); }
		else if (E == Ending::Sued) { Tell({{0.8, K::Say, "M46_Eli_Nobody", Step::Bolt}, {0.8, K::There, "M46_Lena_Nobody", Step::Bolt}, {0.9, K::Say, "M46_Eli_NoForm", Step::Bolt}, {0.6, K::There, "M46_Lena_NoForm", Step::Bolt}, {0.4, K::Bolt, "", Step::Bolt}}); }
		else { Tell({{0.8, K::Say, "M46_Eli_TwoDives", Step::Bolt}, {0.8, K::There, "M46_Lena_TwoDives", Step::Bolt}, {1.0, K::Say, "M46_Eli_Alone", Step::Bolt}, {0.9, K::There, "M46_Lena_Alone", Step::Bolt}}); }
		break;
	case Step::Clip:
		if (E != Ending::Delayed) { Tell({{0.9, K::There, "M46_Lena_After", Step::Clip}, {0.5, K::Say, "M46_Eli_First", Step::Clip}, {0.6, K::There, "M46_Lena_Exactly", Step::Clip}, {0.3, K::Rope, "", Step::Clip}}); }
		else { Tell({{1.0, K::Goes, "", Step::Clip}, {9.0, K::Far, "M46_Lena_Free", Step::Clip}}); }
		break;
	case Step::Lamp:
		if (E != Ending::Delayed) { Tell({{0.8, K::There, "M46_Moss_Lamp", Step::Lamp}, {0.7, K::Say, "M46_Eli_Leave", Step::Lamp}}); }
		else { Tell({{2.6, K::Say, "M46_Eli_Leave", Step::Lamp}}); }
		break;
	case Step::Night: Do(K::Dusk); Tell({{6.5, K::Wall, "", Step::Night}}); break;
	case Step::Done: Do(K::Done); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	Beats.clear();
	Told = 0;
	Down = Next > Step::Things ? 15 : 0;
	Missed = 0;
	Enter(Next, Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Comes: return Has(Began46);
	case Step::Things: return Has(Laid46);
	case Step::Stairs: return Has(Stairs46);
	case Step::Asks: return Has(Rang46);
	case Step::Finding: return Has(Found46);
	case Step::March: return Clock > 5.0;
	case Step::Edge: return Has(Edge46) && bSilent;
	case Step::Bolt: return Pack.Which() == Ending::Delayed ? bSilent && Clock > 3.0 : Has(Bolted46) && bSilent;
	case Step::Clip: return Pack.Which() == Ending::Delayed ? bSilent && Clock > 6.0 : Has(Clipped46) && bSilent;
	case Step::Lamp: return bSilent && Clock > 5.0 && (In.bLamp || Clock > 16.0);
	case Step::Night: return Has(Night46) && bSilent;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(double Dt, const Input& In)
{
	(void)Dt;
	const bool bSilent = Beats.empty() && !In.bSpoken;
	switch (Now)
	{
	case Step::Comes: if (bSilent && Clock > 7.0) { Once(Began46); } break;
	case Step::Things:
		if (In.Put >= 0 && In.Put < static_cast<int>(Proof::Count) && MayPut(static_cast<Proof>(In.Put)))
		{
			// before the box comes what is missing: somebody notices the gap
			const Proof P = static_cast<Proof>(In.Put);
			if (P == Proof::Record) { for (int I = 0; I < Three46; ++I) { if (!Pack.Has(static_cast<Proof>(I)) && (Missed & (1 << I)) == 0) { Misses(static_cast<Proof>(I)); } } }
			Puts(P);
		}
		if (IsDown(Proof::Record) && Beats.empty() && !In.bSpoken) { Once(Laid46); }
		break;
	case Step::Stairs: if (bSilent && Clock > 4.0) { Once(Stairs46); } break;
	case Step::Asks: if (bSilent && Clock > 6.0) { Once(Rang46); } break;
	case Step::Finding: if (bSilent && Clock > 5.0) { Once(Found46); } break;
	case Step::March: break;
	case Step::Edge: if (In.bAtEdge || In.bNearLena) { Once(Edge46); } break;
	case Step::Bolt: if (In.bBolt) { Once(Bolted46); } break;
	case Step::Clip: if (In.bClip) { Once(Clipped46); } break;
	case Step::Lamp: break;
	case Step::Night: if (In.WallFor > 0.0 && bSilent) { Once(Night46); } break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	Quiet = In.bSpoken ? 0.0 : Quiet + Dt;
	while (!Beats.empty() && !In.bSpoken && Quiet >= Beats.front().Wait)
	{
		Cue C;
		C.Kind = Beats.front().Kind;
		C.Text = Beats.front().Text;
		Beats.erase(Beats.begin());
		const bool bWords = C.Kind == CueKind::Say || C.Kind == CueKind::There || C.Kind == CueKind::Radio || C.Kind == CueKind::Far;
		Quiet = 0.0;
		Out.push_back(C);
		if (bWords || Beats.empty() || Beats.front().Wait > 0.0) { break; }
	}
}

std::string Mission::Help(const Input& In) const
{
	(void)In;
	switch (Now)
	{
	case Step::Things: return IsDown(Proof::Record) || !Beats.empty() ? "" : Down == 0 ? "{use} Put it on the table. One thing at a time" : MayPut(Proof::Record) ? "{use} And the box" : "{use} The next one";
	case Step::Edge: return Clock > 12.0 && !Has(Edge46) ? "To the edge. Everybody's there" : "";
	case Step::Bolt: return Beats.empty() && !Has(Bolted46) && Pack.Which() != Ending::Delayed ? "{use} The first bolt" : "";
	case Step::Clip: return Beats.empty() && !Has(Clipped46) && Pack.Which() != Ending::Delayed ? "{clip} Clip in" : "";
	default: return "";
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Comes, Out);
	}
	Clock += Dt;
	Speak(Dt, In, Out);
	Listen(Dt, In);
	while (Now != Step::Done && IsDone(In)) { Enter(static_cast<Step>(static_cast<int>(Now) + 1), Out); }
	if (Now == Step::Done || In.bBusy || In.bSpoken || !Beats.empty()) { return Out; }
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
}  // namespace TD::Mission::Day46
