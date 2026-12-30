#include "TDPlan.h"

#include <algorithm>
#include <cstdlib>

namespace TD::Mission::Plan
{
double Forecast::Above(int Hour) const
{
	return Hour >= 0 && Hour < static_cast<int>(Rain.size()) ? Rain[static_cast<size_t>(Hour)] : 0.0;
}

double Forecast::Below(int Hour) const
{
	const int Then = Hour - Lag;
	return 0.25 * Above(Then - 1) + 0.5 * Above(Then) + 0.25 * Above(Then + 1);
}

Tables FirstExpedition()
{
	Tables T;
	// Six in the evening. It rains until midnight, the night is dry, and from eight to two it pours. What falls arrives below six hours later: the dry night
	// above is a wet one down there, and the only dry shift is the one that begins in the rain.
	T.Sky.Rain = {3.5, 4.0, 3.0, 2.0, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.2, 0.8, 2.5, 4.5, 4.0, 2.0, 1.0, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
	T.Windows = {{"Tonight, 22 to 06", 4, 12}, {"Tomorrow, 06 to 14", 12, 20}, {"Tomorrow, 14 to 22", 20, 28}};
	T.Things = {
		{"FirstAid", "First aid", 1.4, true, false},
		{"Lamps", "Spare lamps", 0.9, true, false},
		{"Water", "Water, four litres", 4.0, true, false},
		{"Anchors", "Anchors, hammer, slings", 3.1, true, false},
		{"Survey", "Survey kit", 2.4, true, true},
		{"Relay", "Radio relay", 2.2, false, false},
		{"Food", "Food for a day", 1.2, false, false},
		{"Stove", "Stove and tea", 1.6, false, false},
		{"Clothes", "Dry clothes", 1.8, false, false},
		{"Meter", "Gas meter", 0.6, false, false},
		{"Camera", "Camera", 0.9, false, false},
		{"Tarp", "Tarpaulin and mats", 2.6, false, false},
		{"Bags", "Two sleeping bags", 3.0, false, false}};
	T.Ropes = {
		{"R20", "20 m", 20.0, 1.3, false, false, 0.0},
		{"R40", "40 m", 40.0, 2.6, false, false, 0.0},
		{"R60", "60 m", 60.0, 3.9, false, true, 40.0},
		{"R100", "100 m", 100.0, 6.4, false, false, 0.0},
		{"Own", "Eli's own, 60 m", 60.0, 4.1, false, false, 0.0}};
	T.Pitches = {{"The rim to the ledge", 33.0}, {"The ledge to the shelf", 24.0}, {"The shelf to the street", 33.0}};
	return T;
}

Choice Blank(const Tables& T)
{
	Choice C;
	C.Has.assign(T.Things.size(), Carrier::Stays);
	C.RopeFor.assign(T.Pitches.size(), -1);
	C.RopeWith.assign(T.Ropes.size(), Carrier::Stays);
	return C;
}

namespace
{
bool Fits(const Tables& T, const Choice& C)
{
	return C.Has.size() == T.Things.size() && C.RopeFor.size() == T.Pitches.size() && C.RopeWith.size() == T.Ropes.size();
}

bool IsRope(const Tables& T, int Rope)
{
	return Rope >= 0 && Rope < static_cast<int>(T.Ropes.size());
}

// Whether this rope is on the plan and does not begin at the rim: then somebody has to bring it there.
bool IsBrought(const Choice& C, int Rope)
{
	return !C.RopeFor.empty() && C.RopeFor.front() != Rope && std::find(C.RopeFor.begin(), C.RopeFor.end(), Rope) != C.RopeFor.end();
}
}  // namespace

double Load(const Tables& T, const Choice& C, Carrier Who)
{
	double Kg = 0.0;
	if (Who == Carrier::Stays || !Fits(T, C)) { return Kg; }
	for (size_t I = 0; I < T.Things.size(); ++I)
	{
		if (C.Has[I] == Who) { Kg += T.Things[I].Kg; }
	}
	for (size_t I = 0; I < T.Ropes.size(); ++I)
	{
		if (C.RopeWith[I] == Who && IsBrought(C, static_cast<int>(I))) { Kg += T.Ropes[I].Kg; }
	}
	return Kg;
}

double Needs(const Tables& T, int First, int Last)
{
	double M = T.Edge + T.Knot + T.Rebelay * std::max(0, Last - First);
	for (int I = std::max(0, First); I <= Last && I < static_cast<int>(T.Pitches.size()); ++I) { M += T.Pitches[static_cast<size_t>(I)].Metres; }
	return M;
}

std::vector<Problem> Check(const Tables& T, const Choice& C)
{
	std::vector<Problem> P;
	if (!Fits(T, C)) { return {{Fault::NoWindow, 0, 0.0}}; }

	// the water first: it is what kills people
	if (C.Window < 0 || C.Window >= static_cast<int>(T.Windows.size())) { P.push_back({Fault::NoWindow, 0, 0.0}); }
	else
	{
		const Window& W = T.Windows[static_cast<size_t>(C.Window)];
		Problem Worst{Fault::Wet, W.From, 0.0};
		for (int H = W.From; H < W.To; ++H)
		{
			if (T.Sky.Below(H) > Worst.By) { Worst = {Fault::Wet, H, T.Sky.Below(H)}; }
		}
		if (Worst.By > T.Dry) { P.push_back(Worst); }
	}

	// the ropes, from the top
	std::vector<int> Hangs;
	const int Pitches = static_cast<int>(T.Pitches.size());
	for (int I = 0; I < Pitches;)
	{
		const int R = C.RopeFor[static_cast<size_t>(I)];
		if (!IsRope(T, R)) { P.push_back({Fault::NoRope, I, 0.0}); ++I; continue; }
		if (std::find(Hangs.begin(), Hangs.end(), R) != Hangs.end()) { P.push_back({Fault::Split, I, 0.0}); ++I; continue; }
		Hangs.push_back(R);
		int Last = I;
		while (Last + 1 < Pitches && C.RopeFor[static_cast<size_t>(Last + 1)] == R) { ++Last; }
		const Rope& It = T.Ropes[static_cast<size_t>(R)];
		if (!It.bChecked) { P.push_back({Fault::Unchecked, R, 0.0}); }
		else if (It.bFlaw) { P.push_back({Fault::Flawed, R, 0.0}); }
		const double Lacks = Needs(T, I, Last) - It.Metres;
		if (Lacks > 1.0e-6) { P.push_back({Fault::Short, Last, Lacks}); }
		I = Last + 1;
	}
	bool bLong = false;
	for (size_t I = 0; I < T.Ropes.size(); ++I)
	{
		bLong |= T.Ropes[I].Metres >= T.Rescue && std::find(C.RopeFor.begin(), C.RopeFor.end(), static_cast<int>(I)) == C.RopeFor.end();
	}
	if (!bLong) { P.push_back({Fault::Rescue, 0, 0.0}); }

	// what they carry
	for (size_t I = 0; I < T.Things.size(); ++I)
	{
		const int N = static_cast<int>(I);
		if (T.Things[I].bMust && C.Has[I] == Carrier::Stays) { P.push_back({Fault::Forgotten, N, 0.0}); }
		if (T.Things[I].bHers && C.Has[I] != Carrier::Stays && C.Has[I] != Carrier::Priya) { P.push_back({Fault::NotHers, N, 0.0}); }
		if (!C.bMoss && C.Has[I] == Carrier::Moss) { P.push_back({Fault::NobodyThere, N, 0.0}); }
	}
	for (size_t I = 0; I < T.Ropes.size(); ++I)
	{
		const int N = static_cast<int>(I);
		if (!IsBrought(C, N)) { continue; }
		if (C.RopeWith[I] == Carrier::Stays) { P.push_back({Fault::LeftBehind, N, 0.0}); }
		if (!C.bMoss && C.RopeWith[I] == Carrier::Moss) { P.push_back({Fault::NobodyThere, 100 + N, 0.0}); }
	}
	const std::array<std::pair<Carrier, double>, 3> Most = {{{Carrier::Eli, T.MostEli}, {Carrier::Priya, T.MostPriya}, {Carrier::Moss, T.MostMoss}}};
	for (size_t I = 0; I < Most.size(); ++I)
	{
		const double Over = Load(T, C, Most[I].first) - Most[I].second;
		if (Over > 1.0e-6) { P.push_back({Fault::Heavy, static_cast<int>(I) + 1, Over}); }
	}
	return P;
}

bool Cut(Tables& T, int Rope)
{
	if (!IsRope(T, Rope)) { return false; }
	auto& R = T.Ropes[static_cast<size_t>(Rope)];
	if (!R.bFlaw || R.FlawAt <= 0.0 || R.FlawAt >= R.Metres) { return false; }
	const double Whole = R.Metres, PerMetre = R.Kg / R.Metres;
	// half a metre of it goes to either side of the bad place
	const double A = R.FlawAt, B = Whole - R.FlawAt - 1.0;
	Plan::Rope Stub = R;
	R.Metres = std::max(A, B);
	Stub.Metres = std::min(A, B);
	const auto Named = [PerMetre](Plan::Rope& It, const char* What)
	{
		It.Kg = It.Metres * PerMetre;
		It.bFlaw = false;
		It.FlawAt = 0.0;
		It.bChecked = true;
		It.Name = std::to_string(static_cast<int>(It.Metres)) + " m, " + What;
	};
	Named(R, "cut");
	Named(Stub, "a stub");
	Stub.Id += "b";
	T.Ropes.push_back(Stub);
	return true;
}

std::string Write(const Choice& C)
{
	std::string S = std::to_string(C.Window) + (C.bMoss ? "m" : "-") + "|";
	for (Carrier W : C.Has) { S += static_cast<char>('0' + static_cast<int>(W)); }
	S += "|";
	for (int R : C.RopeFor) { S += std::to_string(R) + ","; }
	S += "|";
	for (Carrier W : C.RopeWith) { S += static_cast<char>('0' + static_cast<int>(W)); }
	return S;
}

Choice Read(const Tables& T, const std::string& Line)
{
	const Choice Empty = Blank(T);
	std::vector<std::string> Part(1);
	for (char C : Line)
	{
		if (C == '|') { Part.emplace_back(); }
		else { Part.back() += C; }
	}
	if (Part.size() != 4 || Part[0].size() < 2 || Part[1].size() != T.Things.size() || Part[3].size() != T.Ropes.size()) { return Empty; }
	Choice C = Empty;
	C.bMoss = Part[0].back() == 'm';
	C.Window = std::atoi(Part[0].substr(0, Part[0].size() - 1).c_str());
	const auto Who = [](char K) { return K >= '1' && K <= '3' ? static_cast<Carrier>(K - '0') : Carrier::Stays; };
	for (size_t I = 0; I < Part[1].size(); ++I) { C.Has[I] = Who(Part[1][I]); }
	for (size_t I = 0; I < Part[3].size(); ++I) { C.RopeWith[I] = Who(Part[3][I]); }
	size_t N = 0;
	std::string Number;
	for (char K : Part[2])
	{
		if (K != ',') { Number += K; continue; }
		if (N < C.RopeFor.size()) { C.RopeFor[N] = IsRope(T, std::atoi(Number.c_str())) && !Number.empty() ? std::atoi(Number.c_str()) : -1; }
		++N;
		Number.clear();
	}
	if (N != C.RopeFor.size() || C.Window < -1 || C.Window >= static_cast<int>(T.Windows.size())) { return Empty; }
	return C;
}

Tables AsWritten(const std::string& Line)
{
	Tables T = FirstExpedition();
	const size_t At = Line.rfind('|');
	if (At == std::string::npos || Line.size() - At - 1 != T.Ropes.size() + 1) { return T; }
	for (size_t I = 0; I < T.Ropes.size(); ++I)
	{
		if (Cut(T, static_cast<int>(I))) { break; }
	}
	return T;
}
}  // namespace TD::Mission::Plan
