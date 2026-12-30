// THE DROP - mission 3.3 "Finding Lena", see the header.
#include "TDMission33.h"

#include <algorithm>

namespace TD::Mission::Lena
{
namespace
{
const char* const Names33[] = {"van", "path", "cabin", "ditch", "float", "lena", "talk", "second", "map", "done"};
enum Once33
{
	Label33, Go33, Birds33, Jumper33, Knock33, Mug33, Jars33, Four33, Sign33, Helm33, Door33, In33, Water33, Steam33, Plate33, Slate33, Staff33, Line33, Back33, First33, Begin33, Sh33, Rise33, Throw33, Sum33,
	Table33, White33, Count33, Ask33, End33
};

Cue Help33(const char* Text, const char* Pad = "")
{
	Cue C;
	C.Text = Text;
	C.PadText = Pad;
	return C;
}

Cue Only33(CueKind Kind)
{
	Cue C;
	C.Kind = Kind;
	return C;
}
}  // namespace

const char* StepName(Step S) { return Names33[static_cast<int>(S)]; }

Step StepFromName(const std::string& Name)
{
	for (int I = 0; I <= static_cast<int>(Step::Done); ++I)
	{
		if (Name == Names33[I]) { return static_cast<Step>(I); }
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

void Mission::Enter(Step Next, const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	Now = Next;
	Clock = Quiet = 0.0;
	HelpIn = T.StartDelay;
	HelpFor.clear();
	Beats.erase(std::remove_if(Beats.begin(), Beats.end(), [Next](const Beat& B) { return Next > B.Until; }), Beats.end());
	switch (Next)
	{
	case Step::Van:
		Tell({{2.2, K::Say, "M33_Moss_Jam", Step::Van}, {0.9, K::Say, "M33_Eli_Read", Step::Van}, {0.7, K::Say, "M33_Moss_NotJam", Step::Van}, {1.1, K::Say, "M33_Moss_River", Step::Van},
			{0.5, K::Say, "M33_Eli_And", Step::Van}, {0.5, K::Say, "M33_Moss_Ditch", Step::Van}, {1.2, K::Say, "M33_Eli_Coming", Step::Van}, {0.5, K::Say, "M33_Moss_Stay", Step::Van}});
		break;
	case Step::Path: Tell({{0.8, K::Say, "M33_Eli_Say", Step::Path}, {0.6, K::Say, "M33_Moss_Say", Step::Path}}); break;
	case Step::Cabin: break;
	case Step::Ditch: Beats.clear(); break;
	case Step::Float: Tell({{0.6, K::Say, "M33_Eli_HowTo", Step::Float}}); break;
	case Step::Lena:
		Beats.clear();
		Out.push_back(Only33(K::LenaComes));
		Tell({{1.6, K::Hers, "M33_Voice_Top", Step::Lena}, {0.7, K::Say, "M33_Eli_Sorry", Step::Lena}, {0.6, K::Hers, "M33_Voice_Hurry", Step::Lena}, {1.8, K::Say, "M33_Eli_Ward", Step::Lena}});
		Tell({{1.2, K::Hers, In.bFloatsBack ? "M33_Lena_Floats" : "M33_Lena_Live", Step::Lena}});
		Tell({{1.0, K::Hers, In.Timing > 0 ? "M33_Lena_Good" : In.Timing == 0 ? "M33_Lena_Late" : "M33_Lena_Guess", Step::Lena}});
		Tell({{1.0, K::Hers, In.bInside ? "M33_Lena_Door" : "M33_Lena_Shut", Step::Lena}});
		break;
	case Step::Talk: break;
	case Step::Second:
		Beats.clear();
		Out.push_back(Only33(K::PumpTwo));
		Tell({{3.0, K::Hers, "M33_Lena_Sh", Step::Second}, {0.8, K::Say, "M33_Eli_What", Step::Second}, {1.6, K::Hers, "M33_Lena_NotOne", Step::Second}, {0.9, K::Hers, "M33_Lena_Look", Step::Second}});
		break;
	case Step::Map:
		Beats.clear();
		Out.push_back(Only33(K::GoIn));
		break;
	case Step::Done: Out.push_back(Only33(K::Done)); break;
	}
}

std::vector<Cue> Mission::GoTo(Step Next)
{
	std::vector<Cue> Out;
	bStarted = true;
	bWasTalking = false;
	Beats.clear();
	Begun.clear();
	// what lies before it is taken as told
	static const int Upto[] = {0, Birds33, Knock33, Water33, Staff33, First33, Begin33, Sh33, Table33, End33};
	Told = (1ull << Upto[static_cast<int>(Next)]) - 1ull;
	Good = Next > Step::Float ? 3 : 0;
	Hung = Odd = 0;
	Enter(Next, Input(), Out);
	return Out;
}

bool Mission::IsDone(const Input& In) const
{
	const bool bSilent = Beats.empty() && !In.bSpoken && !In.bTalking;
	switch (Now)
	{
	case Step::Van: return In.bOut;
	case Step::Path: return In.Path >= 1.0;
	case Step::Cabin: return In.bDitch;
	case Step::Ditch: return Has(Slate33) && bSilent;
	// she waits as long as he is busy with the floats, and gives him time to think of them
	case Step::Float: return Has(Line33) && bSilent && ((In.bFloatsBack && Quiet > 3.0) || (!In.bCarries && SinceLine > 20.0) || SinceLine > 60.0);
	case Step::Lena: return bSilent;
	case Step::Talk: return Has(Begin33) && In.Next.empty() && bSilent && Quiet > 1.2;
	case Step::Second: return Has(Sum33) && bSilent && Quiet > 1.0;
	case Step::Map: return Has(End33) && bSilent && Quiet > 2.0;
	case Step::Done: return false;
	}
	return false;
}

void Mission::Listen(const Input& In, std::vector<Cue>& Out)
{
	using K = CueKind;
	const bool bSilent = Beats.empty() && !In.bSpoken && !In.bTalking;
	switch (Now)
	{
	case Step::Van: break;
	case Step::Path:
		if (In.Path > 0.30 && bSilent && Once(Birds33)) { Tell({{0.4, K::Say, "M33_Eli_Noise", Step::Cabin}, {0.8, K::Radio, "M33_Moss_Birds", Step::Cabin}, {1.6, K::Say, "M33_Eli_Oh", Step::Cabin}}); }
		if (In.Path > 0.75 && bSilent && Once(Jumper33)) { Tell({{0.6, K::Say, "M33_Eli_Jumper", Step::Cabin}, {0.7, K::Radio, "M33_Moss_Jumper", Step::Cabin}}); }
		break;
	case Step::Cabin:
		if (In.bKnocked && Once(Knock33)) { Tell({{0.5, K::Say, "M33_Eli_Knock", Step::Cabin}}); }
		if (In.bMug && Once(Mug33)) { Tell({{0.4, K::Say, "M33_Eli_Mug", Step::Cabin}, {0.7, K::Radio, "M33_Moss_In", Step::Cabin}}); }
		if (In.bJars && Once(Jars33)) { Tell({{0.4, K::Say, "M33_Eli_Jars", Step::Cabin}}); }
		if (In.bFourteen && Once(Four33)) { Tell({{0.3, K::Say, "M33_Eli_Fourteen", Step::Cabin}}); }
		if (In.bSign && Once(Sign33)) { Tell({{0.4, K::Say, "M33_Eli_Sign", Step::Cabin}}); }
		if (In.bHelmet && Once(Helm33)) { Tell({{0.4, K::Say, "M33_Eli_Helmet", Step::Cabin}}); }
		if (In.bDoorTried && !In.bInside && Once(Door33)) { Tell({{0.3, K::Say, "M33_Eli_Locked", Step::Cabin}, {0.7, K::Radio, "M33_Moss_Open", Step::Cabin}}); }
		if (In.bInside && Once(In33)) { Tell({{1.4, K::Say, "M33_Eli_Nosy", Step::Cabin}}); }
		if ((Has(Mug33) || Has(Jars33) || Clock > 45.0) && In.bKnocked && bSilent && Quiet > 2.5 && Once(Water33)) { Tell({{0.3, K::Say, "M33_Eli_Water", Step::Cabin}}); }
		break;
	case Step::Ditch:
		if (Once(Steam33)) { Tell({{0.9, K::Say, "M33_Eli_Steam", Step::Ditch}}); }
		if (In.bPlate && Once(Plate33)) { Tell({{0.4, K::Say, "M33_Eli_Plate", Step::Ditch}, {0.8, K::Radio, "M33_Moss_Pipe", Step::Ditch}}); }
		if (In.bSlate && Once(Slate33)) { Tell({{0.4, K::Say, "M33_Eli_Slate", Step::Ditch}, {1.2, K::Say, "M33_Eli_Today", Step::Ditch}, {0.9, K::Radio, "M33_Moss_Hands", Step::Ditch}}); }
		break;
	case Step::Float:
		if (In.Hung > Hung) { Hung = In.Hung; Tell({{0.3, K::Say, "M33_Eli_Stuck", Step::Float}}); }
		if (In.Odd > Odd) { Odd = In.Odd; Tell({{0.3, K::Say, "M33_Eli_Odd", Step::Float}}); }
		else if (In.Good > Good) { Tell({{0.2, K::Say, In.Good >= 3 ? "M33_Eli_Three" : In.Good == 2 ? "M33_Eli_Two" : "M33_Eli_One", Step::Float}}); }
		Good = In.Good;
		if (In.bStaff && Once(Staff33)) { Tell({{0.3, K::Say, "M33_Eli_Staff", Step::Float}}); }
		if (In.bLine && Once(Line33)) { Tell({{0.6, K::Say, "M33_Eli_Line", Step::Float}}); }
		if (In.bFloatsBack && Once(Back33)) { Tell({{0.4, K::Say, "M33_Eli_Bucket", Step::Float}}); }
		break;
	case Step::Lena: break;
	case Step::Talk:
		if (bSilent && !Has(Begin33) && Quiet > 0.8)
		{
			(void)Once(Begin33);
			(void)Once(First33);
			Cue C = Only33(K::Talk);
			C.Text = "M33_T_A1";
			Out.push_back(C);
			Quiet = -2.0;                // it takes a moment before he hears that she talks
		}
		else if (bSilent && Has(Begin33) && !In.Next.empty() && In.Next != Begun && Quiet > 0.6)
		{
			Begun = In.Next;
			Cue C = Only33(K::Talk);
			C.Text = "M33_T_H_" + In.Next;
			Out.push_back(C);
			Quiet = -2.0;
		}
		break;
	case Step::Second:
		if (In.Deep > 0.125 && bSilent && Once(Rise33)) { Tell({{0.4, K::Say, "M33_Eli_Rises", Step::Second}, {0.8, K::Hers, "M33_Lena_Throw", Step::Second}}); }
		if (In.bTimedAgain && Once(Sum33))
		{
			Tell({{0.1, K::Hers, "M33_Lena_Fourteen", Step::Second}, {1.0, K::Hers, "M33_Lena_Sixteen", Step::Second}, {2.6, K::Hers, "M33_Lena_Eighty", Step::Second}, {1.0, K::Say, "M33_Eli_Twice", Step::Second},
				{0.7, K::Hers, "M33_Lena_Left", Step::Second}, {1.1, K::Say, "M33_Eli_Five", Step::Second}, {1.4, K::Hers, "M33_Lena_August", Step::Second}, {1.0, K::Say, "M33_Eli_AndNow", Step::Second},
				{1.2, K::Hers, "M33_Lena_February", Step::Second}, {1.0, K::Say, "M33_Eli_January", Step::Second}, {0.9, K::Hers, "M33_Lena_Yes", Step::Second}, {2.8, K::Hers, "M33_Lena_Come", Step::Second}});
		}
		break;
	case Step::Map:
		if (In.bAtTable && Once(Table33))
		{
			Tell({{1.6, K::Hers, "M33_Lena_Sit", Step::Map}, {1.6, K::Hers, "M33_Lena_Window", Step::Map}, {0.7, K::Say, "M33_Eli_Goes", Step::Map}, {1.6, K::Hers, "M33_Lena_Crack", Step::Map},
				{1.2, K::Hers, "M33_Lena_Up", Step::Map}, {1.6, K::Say, "M33_Eli_White", Step::Map}, {1.0, K::Hers, "M33_Lena_White", Step::Map}, {0.7, K::Say, "M33_Eli_Stone", Step::Map}});
		}
		else if (Has(Table33) && bSilent && Quiet > 0.7 && Once(Count33))
		{
			Cue C = Only33(K::Talk);
			C.Text = "M33_T_M1";
			Out.push_back(C);
			Quiet = -2.0;
		}
		if (In.bCounted && bSilent && Once(White33)) { Tell({{1.2, K::Say, "M33_Eli_Like", Step::Map}, {1.2, K::Hers, "M33_Lena_Like", Step::Map}}); }
		else if (Has(White33) && bSilent && Quiet > 1.6 && Once(Ask33))
		{
			Cue C = Only33(K::Talk);
			C.Text = In.bComes ? "M33_T_Y1" : "M33_T_X1";
			Out.push_back(C);
			Quiet = -2.0;
		}
		if (In.bAsked && bSilent && Once(End33))
		{
			if (In.bComes)
			{
				Out.push_back(Only33(K::Boots));
				Tell({{1.6, K::Hers, "M33_Lena_Boot", Step::Map}, {1.4, K::Radio, "M33_Moss_Got", Step::Map}, {0.8, K::Say, "M33_Eli_Boot", Step::Map}});
			}
			else { Tell({{0.9, K::Hers, "M33_Lena_Take", Step::Map}, {1.8, K::Radio, "M33_Moss_Got", Step::Map}, {0.8, K::Say, "M33_Eli_Map", Step::Map}}); }
		}
		break;
	case Step::Done: break;
	}
}

void Mission::Speak(double Dt, const Input& In, std::vector<Cue>& Out)
{
	const bool bSomebody = In.bSpoken || In.bTalking;
	Quiet = bSomebody ? 0.0 : Quiet + Dt;
	if (Beats.empty() || bSomebody || Quiet < Beats.front().Wait) { return; }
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
	case Step::Van: return Help33("Down the path to the cabin");
	case Step::Path: return Help33("Down the path to the cabin");
	case Step::Cabin: return Help33(!In.bKnocked ? "Knock" : Has(Water33) ? "Go after the sound of the water" : "Look round; the door is hers");
	case Step::Ditch: return Help33(In.bSlate ? "" : "Read what is on the slate");
	case Step::Float: return Help33(In.Good < 3 ? "A float into the middle; from the first post to the second" : !In.bStaff ? "How deep is it? Read the staff" : !In.bLine ? "Write it on the slate" : "");
	case Step::Second: return Help33(Has(Rise33) && !In.bTimedAgain ? "Throw a float in, and shout at the first post" : "");
	default: return Help33("");
	}
}

std::vector<Cue> Mission::Tick(double Dt, const Input& In)
{
	std::vector<Cue> Out;
	if (!bStarted)
	{
		bStarted = true;
		Enter(Step::Van, In, Out);
	}
	Clock += Dt;
	if (Has(Line33)) { SinceLine += Dt; }
	Speak(Dt, In, Out);
	Listen(In, Out);
	while (Now != Step::Done && IsDone(In))
	{
		Enter(static_cast<Step>(static_cast<int>(Now) + 1), In, Out);
		Listen(In, Out);
	}
	if (Now == Step::Done || In.bBusy || !Beats.empty() || In.bSpoken || In.bTalking) { return Out; }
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
}  // namespace TD::Mission::Lena
