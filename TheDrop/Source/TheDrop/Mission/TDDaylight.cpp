// THE DROP - see TDDaylight.h.
#include "TDDaylight.h"

#include <algorithm>
#include <cmath>
#include <sstream>

namespace TD { namespace Daylight {

bool Brought::Has(Proof P) const
{
	switch (P)
	{
	case Proof::Page: return bPage;
	case Proof::Ring: return bRing;
	case Proof::Plate: return bPlate;
	case Proof::Record: return bRecord;
	case Proof::Count: break;
	}
	return false;
}

int Brought::Count() const { return (bPage ? 1 : 0) + (bRing ? 1 : 0) + (bPlate ? 1 : 0) + (bRecord ? 1 : 0); }
Ending Brought::Which() const { return Count() >= 4 ? Ending::Charged : Count() >= 2 ? Ending::Sued : Ending::Delayed; }

const char* Name(Proof P)
{
	static const char* const Names[] = {"page", "ring", "plate", "record"};
	return P < Proof::Count ? Names[static_cast<int>(P)] : "";
}

const char* Name(Ending E) { return E == Ending::Charged ? "charged" : E == Ending::Sued ? "sued" : "delayed"; }

bool Read(Brought& Into, const std::string& Words)
{
	std::istringstream All(Words);
	std::string W;
	bool bAny = false;
	while (All >> W)
	{
		bool bKnown = true;
		if (W == "full") { Into.bPage = Into.bRing = Into.bPlate = Into.bNames = true; }
		else if (W == "partial") { Into.bPage = Into.bNames = false; Into.bRing = true; Into.bPlate = false; }
		else if (W == "minimal") { Into.bPage = Into.bRing = Into.bPlate = Into.bNames = false; }
		else if (W == "page") { Into.bPage = true; }
		else if (W == "ring") { Into.bRing = true; }
		else if (W == "plate") { Into.bPlate = true; }
		else if (W == "names") { Into.bNames = true; }
		else { bKnown = false; }
		bAny |= bKnown;
	}
	return bAny;
}

// ------------------------------------------------------------------ the wall
Wall::Wall(int Many, double WideM, double HighM, unsigned Seed)
{
	unsigned S = Seed;
	const auto R = [&S]() { S = S * 1664525u + 1013904223u; return static_cast<double>((S >> 8) & 0xFFFFu) / 65535.0; };
	double At = 0.0;
	for (int I = 0; I < Many; ++I)
	{
		One O;
		// one; and then for a long time nothing; and then it is no use counting
		At += I == 0 ? 0.0 : I == 1 ? 4.2 : I == 2 ? 2.6 : 2.2 / (1.0 + 0.55 * (I - 2)) * (0.6 + 0.8 * R());
		O.From = At;
		O.X = I == 0 ? -0.06 * WideM : (R() - 0.5) * WideM;
		O.Y = I == 0 ? 0.46 * HighM : (0.10 + 0.80 * R()) * HighM;
		O.Climbs = 0.25 + 0.75 * R();
		O.Phase = 6.283 * R();
		All.push_back(O);
	}
	Shown.resize(All.size());
}

double Wall::Lasts() const { return All.empty() ? 0.0 : All.back().From + 2.5; }

int Wall::Lit() const { return static_cast<int>(std::count_if(Shown.begin(), Shown.end(), [](const Light& L) { return L.Bright > 0.05; })); }

void Wall::Tick(double Dt)
{
	Time += Dt;
	for (std::size_t I = 0; I < All.size(); ++I)
	{
		const One& O = All[I];
		Light& L = Shown[I];
		const double Age = Time - O.From;
		if (Age <= 0.0) { L = Light(); continue; }
		// it moves for a second or two, and then it does not
		const double Beat = Age / (2.6 + 1.7 * O.Climbs) + O.Phase;
		const double Steps = std::floor(Beat) + std::min(1.0, (Beat - std::floor(Beat)) * 3.0) - O.Phase;
		L.Across = O.X + 0.22 * std::sin(1.9 * Steps + O.Phase);
		L.Up = O.Y + 0.30 * O.Climbs * Steps;
		L.Bright = std::min(1.0, Age / 1.6) * (0.86 + 0.14 * std::sin(0.8 * Age + O.Phase));
	}
}

} }
