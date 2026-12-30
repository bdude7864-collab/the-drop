#include "TDStory.h"

#include <algorithm>
#include <cmath>

namespace TD::Story
{
namespace
{
	using TD::Mission::Evidence::Item;
	using TD::Mission::Evidence::Worth;

	struct Row
	{
		const char* Is;
		Hand From;
		bool bSays[Sentences];
	};

	constexpr Row Rows[Things] = {
		{"notebook", Hand::Lena, {true, true, false}},
		{"slate", Hand::Lena, {true, false, false}},
		{"gauge", Hand::Carrick, {true, true, false}},
		{"bolt", Hand::Carrick, {false, true, false}},
		{"core", Hand::Rock, {true, false, false}},
		{"paper", Hand::City, {false, false, true}},
		{"rope", Hand::Us, {false, false, true}},
		{"film", Hand::Us, {false, false, true}},
		{"report", Hand::Dead, {false, true, false}},
		{"names", Hand::Dead, {false, false, true}},
	};
	constexpr const char* Lines[Sentences] = {"drains", "knew", "hides"};
}

std::string Table::Write() const
{
	std::string Out;
	for (const Pair& P : Laid)
	{
		if (!Out.empty()) { Out += '|'; }
		Out += std::string(Name(P.A)) + '+' + Name(P.B);
	}
	return Out;
}

bool Table::Read(const std::string& Line)
{
	const auto Find = [](const std::string& Word)
	{
		for (int I = 0; I < Things; ++I) { if (Word == Rows[I].Is) { return static_cast<Thing>(I); } }
		return Thing::Count;
	};
	std::array<Pair, Sentences> New{};
	std::size_t At = 0;
	for (int I = 0; I < Sentences; ++I)
	{
		const std::size_t Plus = Line.find('+', At), End = Line.find('|', At);
		if (Plus == std::string::npos || (End == std::string::npos) != (I == Sentences - 1) || (End != std::string::npos && End < Plus)) { return false; }
		Pair& P = New[static_cast<std::size_t>(I)];
		P.A = Find(Line.substr(At, Plus - At));
		P.B = Find(Line.substr(Plus + 1, (End == std::string::npos ? Line.size() : End) - Plus - 1));
		if (!P.IsWhole() || !SaysIt(P.A, static_cast<Sentence>(I)) || !SaysIt(P.B, static_cast<Sentence>(I))) { return false; }
		At = End + 1;
	}
	Laid = New;
	return true;
}

double Rake(double Degrees)
{
	constexpr double Rad = 3.14159265358979323846 / 180.0, DepthToPitch = 0.2, Enough = 12.0;      // lines a third of a millimetre deep every millimetre and a half
	const double A = (std::min)((std::max)(Degrees, 0.0), 90.0) * Rad;
	if (A < 1.0e-4) { return 0.0; }
	return (std::min)(1.0, DepthToPitch / std::tan(A)) * (std::min)(1.0, std::sin(A) / std::sin(Enough * Rad));
}

int Crowd(double Seconds)
{
	const double S = (std::max)(Seconds, 0.0);
	return 3 + static_cast<int>(std::floor(29.0 * (1.0 - std::exp(-(S / 62.0) * (S / 62.0)))));      // nobody, and then everybody
}

const char* Name(Thing T) { return T == Thing::Count ? "nothing" : Rows[static_cast<int>(T)].Is; }
const char* Name(Sentence S) { return S == Sentence::Count ? "nothing" : Lines[static_cast<int>(S)]; }

Table::Table()
{
	for (int I = 0; I < Things; ++I)
	{
		bThere[static_cast<std::size_t>(I)] = bReadable[static_cast<std::size_t>(I)] = true;
		Whose[static_cast<std::size_t>(I)] = Rows[I].From;
	}
}

void Table::Bring(const TD::Mission::Evidence::Set& From)
{
	const auto Put = [this](Thing T, Worth Least)
	{
		const std::size_t I = static_cast<std::size_t>(T);
		bThere[I] = Least != Worth::None;
		Whose[I] = Least == Worth::Copied ? Hand::Us : Hand::Dead;
	};
	const Worth Last = From.Get(Item::Last), Pressed = From.Get(Item::Pressed), Tallies = From.Get(Item::Tallies), Men = From.Get(Item::Names);
	Put(Thing::Report, Last < Pressed ? Last : Pressed);          // one half of it alone says nothing
	Put(Thing::Names, Men == Worth::None ? Tallies : Men);        // the board, if nobody looked at the rail
}

bool Table::SaysIt(Thing T, Sentence S) { return T != Thing::Count && S != Sentence::Count && Rows[static_cast<int>(T)].bSays[static_cast<int>(S)]; }

bool Table::IsUsed(Thing T) const
{
	for (const Pair& P : Laid)
	{
		if (T != Thing::Count && (P.A == T || P.B == T)) { return true; }
	}
	return false;
}

Verdict Table::Judge(Sentence S, Thing A, Thing B) const
{
	if (S == Sentence::Count || A == Thing::Count || B == Thing::Count || !Has(A) || !Has(B)) { return Verdict::Missing; }
	const Pair& Mine = Laid[static_cast<std::size_t>(S)];
	const auto Elsewhere = [this, &Mine](Thing T) { return IsUsed(T) && Mine.A != T && Mine.B != T; };
	if (A == B || Elsewhere(A) || Elsewhere(B)) { return Verdict::Twice; }
	if (!SaysIt(A, S) || !SaysIt(B, S)) { return Verdict::SaysNothing; }
	if (!bReadable[static_cast<std::size_t>(A)] || !bReadable[static_cast<std::size_t>(B)]) { return Verdict::Unreadable; }
	const Hand Of = From(A), And = From(B);
	const auto Ours = [](Hand H) { return H == Hand::Us || H == Hand::Lena; };       // Lena sits at this table too
	if (Ours(Of) && Ours(And)) { return Verdict::OnlyUs; }
	return Of == And ? Verdict::SameHand : Verdict::Stands;
}

Verdict Table::Lay(Sentence S, Thing A, Thing B)
{
	const Verdict V = Judge(S, A, B);
	if (V == Verdict::Stands)
	{
		Laid[static_cast<std::size_t>(S)].A = A;
		Laid[static_cast<std::size_t>(S)].B = B;
	}
	else if (V != Verdict::Missing) { ++Wrong; }
	return V;
}

int Table::Standing() const
{
	int N = 0;
	for (const Pair& P : Laid) { N += P.IsWhole() ? 1 : 0; }
	return N;
}

bool Table::CanStillStand(Sentence S) const
{
	for (int A = 0; A < Things; ++A)
	{
		for (int B = A + 1; B < Things; ++B)
		{
			if (Judge(S, static_cast<Thing>(A), static_cast<Thing>(B)) == Verdict::Stands) { return true; }
		}
	}
	return false;
}
}  // namespace TD::Story
