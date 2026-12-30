// THE DROP - the sheet on the map table, the logic. See TDPlanDesk.h.
#include "TDPlanDesk.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace TD::Mission::Plan
{
namespace
{
constexpr int Begins = 18;       // six in the evening

// The next of N values, from -1 (nothing yet) on; nothing is one of them if bNone.
int Next(int Now, int N, int Way, bool bNone)
{
	const int Low = bNone ? -1 : 0, Count = N - Low;
	if (Count <= 0) { return Now; }
	if (Now < Low) { return Way > 0 ? Low : N - 1; }
	return Low + ((Now - Low + Way) % Count + Count) % Count;
}

Carrier NextHands(Carrier Now, int Way, bool bMoss)
{
	return static_cast<Carrier>(Next(static_cast<int>(Now), bMoss ? 4 : 3, Way, false));
}

std::string Number(double V, int Digits)
{
	char Text[32];
	std::snprintf(Text, sizeof(Text), "%.*f", Digits, V);
	return Text;
}

// "four", because people do not speak in figures
std::string Word(int N)
{
	static const char* const Words[] = {"no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"};
	return N >= 0 && N <= 12 ? Words[N] : std::to_string(N);
}

std::string Capital(std::string S)
{
	if (!S.empty() && S[0] >= 'a' && S[0] <= 'z') { S[0] = static_cast<char>(S[0] - 'a' + 'A'); }
	return S;
}

std::string Small(std::string S)
{
	if (!S.empty() && S[0] >= 'A' && S[0] <= 'Z') { S[0] = static_cast<char>(S[0] - 'A' + 'a'); }
	return S;
}

template <class V>
const V* AtOrNone(const std::vector<V>& Of, int I)
{
	return I >= 0 && I < static_cast<int>(Of.size()) ? &Of[static_cast<size_t>(I)] : nullptr;
}
}  // namespace

const char* NameOf(Carrier Who)
{
	switch (Who)
	{
	case Carrier::Eli: return "Eli";
	case Carrier::Priya: return "Priya";
	case Carrier::Moss: return "Moss";
	default: return "stays here";
	}
}

std::string Clock(int Hour)
{
	const int H = ((Begins + Hour) % 24 + 24) % 24;
	return (H < 10 ? "0" : "") + std::to_string(H) + ":00";
}

std::vector<Row> Desk::Rows() const
{
	using K = Row::Kind;
	std::vector<Row> R = {{K::When, 0}, {K::Moss, 0}};
	for (size_t I = 0; I < T.Things.size(); ++I) { R.push_back({K::Thing, static_cast<int>(I)}); }
	int Above = -1;
	for (size_t I = 0; I < T.Pitches.size() && I < C.RopeFor.size(); ++I)
	{
		R.push_back({K::Line, static_cast<int>(I)});
		const int Rope = C.RopeFor[I];
		// a rope that begins at the rim is let down from there, and one that comes from above runs on; every other one has to be carried down first
		const bool bFirst = std::find(C.RopeFor.begin(), C.RopeFor.begin() + static_cast<std::ptrdiff_t>(I), Rope) == C.RopeFor.begin() + static_cast<std::ptrdiff_t>(I);
		if (I > 0 && Rope >= 0 && Rope != Above && bFirst) { R.push_back({K::Bearer, Rope}); }
		Above = Rope;
	}
	R.push_back({K::Sign, 0});
	return R;
}

int Desk::Where() const
{
	const std::vector<Row> R = Rows();
	const auto It = std::find(R.begin(), R.end(), At);
	return It == R.end() ? 0 : static_cast<int>(It - R.begin());
}

void Desk::Go(int Steps)
{
	const std::vector<Row> R = Rows();
	const int N = static_cast<int>(R.size());
	At = R[static_cast<size_t>(((Where() + Steps) % N + N) % N)];
}

void Desk::Jump(int Way)
{
	const std::vector<Row> R = Rows();
	const auto Part = [](const Row& Q) { return Q.What == Row::Kind::Bearer ? Row::Kind::Line : Q.What; };
	std::vector<int> Starts;
	int Mine = 0;
	for (int I = 0; I < static_cast<int>(R.size()); ++I)
	{
		if (I == 0 || Part(R[static_cast<size_t>(I)]) != Part(R[static_cast<size_t>(I - 1)])) { Starts.push_back(I); }
		if (R[static_cast<size_t>(I)] == At) { Mine = static_cast<int>(Starts.size()) - 1; }
	}
	const int N = static_cast<int>(Starts.size());
	At = R[static_cast<size_t>(Starts[static_cast<size_t>(((Mine + Way) % N + N) % N)])];
}

void Desk::Put(const Row& Q)
{
	const std::vector<Row> R = Rows();
	if (std::find(R.begin(), R.end(), Q) != R.end()) { At = Q; }
}

void Desk::Turn(int Way)
{
	const size_t I = static_cast<size_t>((std::max)(At.Index, 0));
	switch (At.What)
	{
	case Row::Kind::When: C.Window = Next(C.Window, static_cast<int>(T.Windows.size()), Way, false); break;
	case Row::Kind::Moss: C.bMoss = !C.bMoss; break;
	case Row::Kind::Thing: C.Has[I] = NextHands(C.Has[I], Way, C.bMoss); break;
	case Row::Kind::Line: C.RopeFor[I] = Next(C.RopeFor[I], static_cast<int>(T.Ropes.size()), Way, true); break;
	case Row::Kind::Bearer: C.RopeWith[I] = NextHands(C.RopeWith[I], Way, C.bMoss); break;
	case Row::Kind::Sign: break;
	}
	Settle();
}

// What Moss was to carry stays here if he does, and nobody carries a rope that nobody needs down there.
void Desk::Settle()
{
	if (!C.bMoss)
	{
		std::replace(C.Has.begin(), C.Has.end(), Carrier::Moss, Carrier::Stays);
		std::replace(C.RopeWith.begin(), C.RopeWith.end(), Carrier::Moss, Carrier::Stays);
	}
	const std::vector<Row> R = Rows();
	for (size_t I = 0; I < C.RopeWith.size(); ++I)
	{
		const Row Its{Row::Kind::Bearer, static_cast<int>(I)};
		if (std::find(R.begin(), R.end(), Its) == R.end()) { C.RopeWith[I] = Carrier::Stays; }
	}
	if (std::find(R.begin(), R.end(), At) == R.end()) { At = R.back(); }
}

void Desk::Take(const Tables& New)
{
	T = New;
	C.Has.resize(T.Things.size(), Carrier::Stays);
	C.RopeFor.resize(T.Pitches.size(), -1);
	C.RopeWith.resize(T.Ropes.size(), Carrier::Stays);
	Settle();
}

Remark Says(const Tables& T, const Problem& P)
{
	const Thing* Th = AtOrNone(T.Things, P.Index);
	const Rope* Ro = AtOrNone(T.Ropes, P.Index >= 100 ? P.Index - 100 : P.Index);
	switch (P.What)
	{
	case Fault::NoWindow: return {"Priya Shah", "When, though? That's the one thing on here that can drown us."};
	case Fault::Wet:
		return {"Priya Shah", "Look at the bottom row. At " + Clock(P.Index) + " that's " + Number(P.By, 1) + " millimetres an hour, and we'd be standing under it."};
	case Fault::NoRope:
	{
		const Pitch* Pi = AtOrNone(T.Pitches, P.Index);
		return {"Moss", "And from " + (Pi ? Small(Pi->Name) : std::string("there")) + "? Were you going to jump?"};
	}
	case Fault::Split: return {"Moss", "That rope's already hanging somewhere else. It can't be in two places. I've tried it."};
	case Fault::Unchecked: return {"Moss", "Nobody's had that one through their hands yet. " + (Ro ? "The " + Ro->Name + "." : std::string())};
	case Fault::Flawed: return {"Eli", "Not that one. That's the one with the flat place in it."};
	case Fault::Short:
	{
		const int M = (std::max)(1, static_cast<int>(std::ceil(P.By - 1.0e-6)));
		const std::string Metres = Word(M) + (M == 1 ? " metre" : " metres");
		return {"Moss", "That's " + Metres + " short. I'd notice, around the last " + (M == 1 ? "metre" : Metres) + "."};
	}
	case Fault::Rescue: return {"Moss", "Leave me the long one. If it goes wrong, that's what I come down on."};
	// "Water, four litres": only the water of it
	case Fault::Forgotten: return {"Priya Shah", "No " + (Th ? Small(Th->Name.substr(0, Th->Name.find(','))) : std::string("kit")) + "? Then no me either."};
	case Fault::NotHers: return {"Priya Shah", "The survey kit stays with me. It isn't that I don't trust you. It is a bit."};
	case Fault::LeftBehind: return {"Moss", "And who's got " + (Ro ? "the " + Ro->Name : std::string("that rope")) + "? It won't follow you down."};
	case Fault::Heavy:
	{
		const int Over = (std::max)(1, static_cast<int>(std::ceil(P.By - 1.0e-6)));
		const std::string Kilos = Capital(Word(Over)) + (Over == 1 ? " kilo" : " kilos") + " too many";
		if (P.Index == 2) { return {"Priya Shah", Kilos + " for me. I'd like to say yes. I'd really like to."}; }
		if (P.Index == 3) { return {"Moss", Kilos + " on my back. My knees would want a word."}; }
		return {"Moss", Kilos + " on you. It's not the going down. It's the ninety metres after."};
	}
	case Fault::NobodyThere: return {"Moss", "I'm up here with the radio, remember. I can't carry it from up here."};
	}
	return {"Moss", "No."};
}

Remark Agreed()
{
	return {"Priya Shah", "That works. I've been over it twice, and it still works."};
}
}  // namespace TD::Mission::Plan
