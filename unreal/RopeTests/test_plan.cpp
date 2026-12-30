// The plan at the map table (Mission/TDPlan): forecast, packs, ropes, and what is wrong with a plan.
#include <cmath>
#include <cstdio>
#include <string>

#include "../Source/TheDrop/Mission/TDPlan.h"
#include "../Source/TheDrop/Mission/TDPlanDesk.h"

using namespace TD::Mission::Plan;

namespace
{
int Passed = 0, Failed = 0;

void Report(const char* What, bool bOk, const std::string& Seen = "")
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", What, Seen.c_str());
	(bOk ? Passed : Failed)++;
}

bool Near(double A, double B) { return std::fabs(A - B) < 1.0e-6; }

int Of(const Tables& T, const char* Id)
{
	for (size_t I = 0; I < T.Things.size(); ++I) { if (T.Things[I].Id == Id) { return static_cast<int>(I); } }
	return -1;
}

int RopeOf(const Tables& T, const char* Id)
{
	for (size_t I = 0; I < T.Ropes.size(); ++I) { if (T.Ropes[I].Id == Id) { return static_cast<int>(I); } }
	return -1;
}

// The first problem of that kind, if there is one.
struct Hit
{
	bool bThere = false;
	Problem P;
	explicit operator bool() const { return bThere; }
	const Problem* operator->() const { return &P; }
};

Hit Find(const std::vector<Problem>& P, Fault What)
{
	for (const Problem& X : P) { if (X.What == What) { return {true, X}; } }
	return {};
}

std::string Names(const std::vector<Problem>& P)
{
	std::string S;
	for (const Problem& X : P) { S += std::to_string(static_cast<int>(X.What)) + ":" + std::to_string(X.Index) + " "; }
	return S;
}

void Give(Choice& C, const Tables& T, const char* Id, Carrier Who) { C.Has[static_cast<size_t>(Of(T, Id))] = Who; }

// All ropes through the hands, the bad one cut, and a plan that works.
Choice Good(Tables& T)
{
	for (Rope& R : T.Ropes) { R.bChecked = true; }
	Cut(T, RopeOf(T, "R60"));
	Choice C = Blank(T);
	C.Window = 1;
	for (const char* Id : {"Water", "Anchors", "FirstAid"}) { Give(C, T, Id, Carrier::Eli); }
	for (const char* Id : {"Survey", "Lamps"}) { Give(C, T, Id, Carrier::Priya); }
	C.RopeFor = {RopeOf(T, "R40"), RopeOf(T, "R60"), RopeOf(T, "Own")};
	C.RopeWith[static_cast<size_t>(RopeOf(T, "R60"))] = Carrier::Eli;
	C.RopeWith[static_cast<size_t>(RopeOf(T, "Own"))] = Carrier::Eli;
	return C;
}

void TestSky()
{
	const Tables T = FirstExpedition();
	Report("sky: thirty hours", T.Sky.Rain.size() == 30);
	Report("sky: nothing before now and after the last hour", T.Sky.Above(-1) == 0.0 && T.Sky.Above(30) == 0.0);
	double Rain = 0.0, Ran = 0.0;
	for (int H = 0; H < 30; ++H) { Rain += T.Sky.Above(H); }
	for (int H = 0; H < 60; ++H) { Ran += T.Sky.Below(H); }
	Report("sky: what falls arrives, all but what had begun to run before", Ran > Rain - T.Sky.Above(0) * 0.25 - 1e-9 && Ran <= Rain + 1e-9, std::to_string(Rain) + " " + std::to_string(Ran));
	int Good = 0, Which = -1;
	for (int W = 0; W < 3; ++W)
	{
		Tables U = T;
		Choice C = ::Good(U);
		C.Window = W;
		if (!Find(Check(U, C), Fault::Wet)) { ++Good; Which = W; }
	}
	Report("sky: one window of the three is dry below", Good == 1 && Which == 1, std::to_string(Which));
	double Over = 0.0;
	for (int H = T.Windows[1].From; H < T.Windows[1].To; ++H) { Over += T.Sky.Above(H); }
	Report("sky: and it is the one in which it pours above", Over > 10.0, std::to_string(Over));
}

void TestGood()
{
	Tables T = FirstExpedition();
	const Choice C = Good(T);
	const auto P = Check(T, C);
	Report("good: a plan can be made with which everybody is content", P.empty(), Names(P));
	Report("good: nobody carries the rope that begins at the rim", Near(Load(T, C, Carrier::Eli), 4.0 + 3.1 + 1.4 + T.Ropes[2].Kg + 4.1), std::to_string(Load(T, C, Carrier::Eli)));
	Report("good: hers", Near(Load(T, C, Carrier::Priya), 2.4 + 0.9));
	// what is left over is not enough for everything: something nice stays behind
	double Left = T.MostEli + T.MostPriya - Load(T, C, Carrier::Eli) - Load(T, C, Carrier::Priya), Nice = 0.0;
	for (const Thing& X : T.Things) { Nice += X.bMust ? 0.0 : X.Kg; }
	Report("good: not everything nice fits in, and most of it does", Nice > Left && Nice < Left + 4.0, std::to_string(Nice) + " into " + std::to_string(Left));
	Choice D = C;
	D.bMoss = true;
	for (size_t I = 0; I < T.Things.size(); ++I) { if (D.Has[I] == Carrier::Stays) { D.Has[I] = Carrier::Moss; } }
	Report("good: with Moss all of it fits", Check(T, D).empty(), Names(Check(T, D)));
}

void TestRopes()
{
	Tables T = FirstExpedition();
	Report("rope: 33 m need 36.5", Near(Needs(T, 0, 0), 36.5) && Near(Needs(T, 1, 1), 27.5));
	Report("rope: 57 m in one go need 61.5", Near(Needs(T, 0, 1), 61.5) && Near(Needs(T, 1, 2), 61.5));
	Report("rope: down to the street in one go", Near(Needs(T, 0, 2), 95.5));
	Choice C = Good(T);
	const int Own = RopeOf(T, "Own"), Long = RopeOf(T, "R100"), Forty = RopeOf(T, "R40"), Short = RopeOf(T, "R20");
	C.RopeFor = {Forty, Own, Own};
	Hit X = Find(Check(T, C), Fault::Short);
	Report("rope: sixty metres are a metre and a half short", X && Near(X->By, 1.5) && X->Index == 2);
	C.RopeFor = {Long, Long, Long};
	auto P = Check(T, C);
	Report("rope: a hundred would reach, but it has to stay on the rim", !Find(P, Fault::Short) && Find(P, Fault::Rescue) && P.size() == 1, Names(P));
	C = Good(T);
	C.RopeFor[1] = Short;
	C.RopeWith[static_cast<size_t>(Short)] = Carrier::Priya;
	X = Find(Check(T, C), Fault::Short);
	Report("rope: twenty are not enough for the short pitch", X && Near(X->By, 7.5) && X->Index == 1);
	C = Good(T);
	C.RopeFor = {Forty, Own, Forty};
	X = Find(Check(T, C), Fault::Split);
	Report("rope: one rope cannot hang in two places", X && X->Index == 2);
	C = Good(T);
	C.RopeWith[static_cast<size_t>(Own)] = Carrier::Stays;
	X = Find(Check(T, C), Fault::LeftBehind);
	Report("rope: somebody has to carry it there", X && X->Index == Own);
	C = Blank(T);
	Report("rope: an empty sheet lacks three ropes", [&] { int N = 0; for (const Problem& Q : Check(T, C)) { N += Q.What == Fault::NoRope; } return N == 3; }());
}

void TestHands()
{
	Tables T = FirstExpedition();
	Tables Cutted = T;
	Choice C = Good(Cutted);
	C.RopeWith.pop_back();       // before the cut there is no stub
	auto P = Check(T, C);
	int N = 0;
	for (const Problem& Q : P) { N += Q.What == Fault::Unchecked; }
	Report("hands: a rope that nobody has run through his hands goes nowhere", N == 3, Names(P));
	for (Rope& R : T.Ropes) { R.bChecked = true; }
	Hit X = Find(Check(T, C), Fault::Flawed);
	Report("hands: the bad one is found", X && X->Index == RopeOf(T, "R60"));
	Report("hands: only a bad one is cut", !Cut(T, RopeOf(T, "R40")) && !Cut(T, 77) && !Cut(T, -1) && T.Ropes.size() == 5);
	const double Kg = T.Ropes[2].Kg;
	Report("hands: cut", Cut(T, 2) && T.Ropes.size() == 6);
	Report("hands: forty metres and a stub of nineteen", Near(T.Ropes[2].Metres, 40.0) && Near(T.Ropes[5].Metres, 19.0), T.Ropes[2].Name + "; " + T.Ropes[5].Name);
	Report("hands: a metre of it is in the bin", Near(T.Ropes[2].Kg + T.Ropes[5].Kg, Kg * 59.0 / 60.0));
	Report("hands: and once is enough", !Cut(T, 2) && !T.Ropes[2].bFlaw);
}

void TestPacks()
{
	Tables T = FirstExpedition();
	Choice C = Good(T);
	Give(C, T, "FirstAid", Carrier::Stays);
	Hit X = Find(Check(T, C), Fault::Forgotten);
	Report("packs: nobody goes without first aid", X && X->Index == Of(T, "FirstAid"));
	C = Good(T);
	Give(C, T, "Survey", Carrier::Eli);
	X = Find(Check(T, C), Fault::NotHers);
	Report("packs: she gives her instruments to nobody", X && X->Index == Of(T, "Survey"));
	C = Good(T);
	for (const char* Id : {"Tarp", "Relay"}) { Give(C, T, Id, Carrier::Eli); }
	X = Find(Check(T, C), Fault::Heavy);
	Report("packs: too heavy for him", X && X->Index == 1 && X->By > 0.0, X ? std::to_string(X->By) : "");
	C = Good(T);
	Give(C, T, "Food", Carrier::Moss);
	X = Find(Check(T, C), Fault::NobodyThere);
	Report("packs: Moss carries nothing as long as he stays", X && X->Index == Of(T, "Food"));
	C.bMoss = true;
	Report("packs: and does when he comes", Check(T, C).empty());
	Choice Wrong;
	Report("packs: a sheet for other tables is no plan", !Check(T, Wrong).empty() && Load(T, Wrong, Carrier::Eli) == 0.0);
	C = Good(T);
	C.Window = 9;
	Report("packs: a window there is not", bool(Find(Check(T, C), Fault::NoWindow)));
}

void TestSave()
{
	Tables T = FirstExpedition();
	Choice C = Good(T);
	C.bMoss = true;
	Give(C, T, "Food", Carrier::Moss);
	const std::string Line = Write(C);
	const Choice D = Read(T, Line);
	Report("save: comes back as it was", Write(D) == Line && D.bMoss && D.Window == 1 && D.RopeFor == C.RopeFor && D.Has == C.Has && D.RopeWith == C.RopeWith, Line);
	Tables Two = FirstExpedition();
	for (Rope& R : Two.Ropes) { R.bChecked = true; }
	Cut(Two, 2);
	const std::string After = "1-|2211210000000|4,1,2,|021000";      // as it was signed in the game, with the bad rope cut
	const Choice E = Read(AsWritten(After), After);
	Report("save: whoever comes after 2.1 can read it although a rope was cut", AsWritten(After).Ropes.size() == Two.Ropes.size() && Write(E) == After && E.Has[5] == Carrier::Eli && Read(FirstExpedition(), After).Window == -1);
	const size_t First = FirstExpedition().Ropes.size();
	const std::string Whole = Write(Blank(FirstExpedition()));
	Report("save: and one that was not cut stays as it is", Write(Read(AsWritten(Line), Line)) == Line && AsWritten(Whole).Ropes.size() == First && AsWritten("").Ropes.size() == First);
	Report("save: an empty sheet too", Write(Read(T, Write(Blank(T)))) == Write(Blank(T)));
	bool bSafe = true;
	for (const char* Bad : {"", "|||", "1-", "1-|000|0,1,2,|00000", "99-|0000000000000|0,1,2,|000000", "1m|0000000000000|0,1,|000000", "1m|0000000000000|7,-4,x,|000000", "m|0000000000000|0,1,2,|000000"})
	{
		const Choice X = Read(T, Bad);
		bSafe &= X.Has.size() == T.Things.size() && X.RopeFor.size() == T.Pitches.size() && X.RopeWith.size() == T.Ropes.size() && X.Window >= -1 && X.Window < 3;
		for (int R : X.RopeFor) { bSafe &= R >= -1 && R < static_cast<int>(T.Ropes.size()); }
		Check(T, X);
	}
	Report("save: a broken line does no harm", bSafe);
}
// The sheet he fills in with four keys: every row is reached, every value comes round again, and what he can put there is enough for a plan that holds.
void TestDesk()
{
	using K = Row::Kind;
	Tables T = FirstExpedition();
	for (Rope& R : T.Ropes) { R.bChecked = true; }
	Cut(T, 2);
	Desk D(T);
	const size_t Plain = D.Rows().size();
	Report("desk: a row for the window, for Moss, for every thing and pitch, and one to sign", Plain == 2 + T.Things.size() + T.Pitches.size() + 1, std::to_string(Plain));
	Report("desk: he begins at the top", D.Here() == Row{K::When, 0} && D.Where() == 0);
	D.Go(-1);
	Report("desk: up from the first is the last", D.Here().What == K::Sign && D.Where() == static_cast<int>(Plain) - 1);
	D.Go(1);
	Report("desk: and down again the first", D.Here().What == K::When);

	bool bRound = true;
	for (const Row& R : D.Rows())
	{
		Desk E = D;
		E.Put(R);
		const std::string Before = Write(E.C);
		int N = 0;
		do { E.Turn(1); ++N; } while (Write(E.C) != Before && N < 20 && R.What != K::When && R.What != K::Sign);
		if (R.What != K::When && R.What != K::Sign) { bRound = bRound && N > 1 && N < 20; }
		E.Turn(1);
		const std::string There = Write(E.C);
		E.Turn(1);
		E.Turn(-1);
		bRound = bRound && Write(E.C) == There;
	}
	Report("desk: every row comes round, and back is the other way of on", bRound);

	D.Put({K::Thing, 6});
	D.Turn(1);
	D.Turn(1);
	D.Turn(1);
	Report("desk: nothing goes to Moss while he stays up", D.C.Has[6] == Carrier::Stays);
	D.Put({K::Moss, 0});
	D.Turn(1);
	D.Put({K::Thing, 6});
	D.Turn(-1);
	Report("desk: he can carry it when he comes", D.C.bMoss && D.C.Has[6] == Carrier::Moss);
	D.Put({K::Moss, 0});
	D.Turn(1);
	Report("desk: when he stays after all, so does what he had", !D.C.bMoss && D.C.Has[6] == Carrier::Stays);

	// his own from the rim, the cut one on the second pitch, and that has to be brought there
	const auto Set = [&D](const Row& R, const auto& Is) { D.Put(R); for (int I = 0; I < 12 && !Is(); ++I) { D.Turn(1); } return Is(); };
	bool bAll = Set({K::Line, 0}, [&D] { return D.C.RopeFor[0] == 4; });
	bAll = Set({K::Line, 1}, [&D] { return D.C.RopeFor[1] == 1; }) && bAll;
	Report("desk: a rope that begins further down gets a row for who brings it", D.Rows().size() == Plain + 1);
	bAll = Set({K::Line, 2}, [&D] { return D.C.RopeFor[2] == 2; }) && bAll;
	bAll = Set({K::Bearer, 1}, [&D] { return D.C.RopeWith[1] == Carrier::Priya; }) && bAll;
	bAll = Set({K::Bearer, 2}, [&D] { return D.C.RopeWith[2] == Carrier::Eli; }) && bAll;
	bAll = Set({K::When, 0}, [&D] { return D.C.Window == 1; }) && bAll;
	for (int I = 0; I < 5; ++I) { bAll = Set({K::Thing, I}, [&D, I] { return D.C.Has[static_cast<size_t>(I)] == (I == 4 ? Carrier::Priya : I < 2 ? Carrier::Priya : Carrier::Eli); }) && bAll; }
	std::string Wrong;
	for (const Problem& P : D.Ask()) { Wrong += Says(D.T, P).Line + " / "; }
	Report("desk: with these keys one gets to a plan that holds", bAll && D.Ask().empty(), Wrong);
	D.Put({K::Line, 1});
	while (D.C.RopeFor[1] != 4) { D.Turn(1); }
	Report("desk: the rope from above runs on: nobody has to carry it, and nobody still has the other one", D.Rows().size() == Plain + 1 && D.C.RopeWith[1] == Carrier::Stays);

	Desk J(T);
	std::string Parts;
	for (int I = 0; I < 6; ++I) { Parts += std::to_string(static_cast<int>(J.Here().What)); J.Jump(1); }
	Report("desk: part by part", Parts == "012350", Parts);

	Desk L(FirstExpedition());
	L.Put({K::Thing, 3});
	L.Turn(1);
	Tables Later = FirstExpedition();
	Later.Ropes[2].bChecked = true;
	Cut(Later, 2);
	L.Take(Later);
	Report("desk: he cuts a rope, and what he had written down stays", L.C.Has[3] == Carrier::Eli && L.C.RopeWith.size() == Later.Ropes.size() && L.Here() == Row{K::Thing, 3});
}

// Somebody says something about every fault there is, and it reads like a sentence.
void TestRemarks()
{
	Tables T = FirstExpedition();
	const std::vector<Problem> All = {{Fault::NoWindow, 0, 0.0}, {Fault::Wet, 14, 3.24}, {Fault::NoRope, 1, 0.0}, {Fault::Split, 2, 0.0}, {Fault::Unchecked, 1, 0.0}, {Fault::Flawed, 2, 0.0},
		{Fault::Short, 0, 3.5}, {Fault::Short, 0, 0.4}, {Fault::Rescue, 0, 0.0}, {Fault::Forgotten, 0, 0.0}, {Fault::NotHers, 4, 0.0}, {Fault::LeftBehind, 1, 0.0}, {Fault::Heavy, 1, 2.1},
		{Fault::Heavy, 2, 0.6}, {Fault::Heavy, 3, 1.0}, {Fault::NobodyThere, 2, 0.0}, {Fault::NobodyThere, 101, 0.0}, {Fault::Forgotten, 99, 0.0}, {Fault::LeftBehind, 99, 0.0}};
	bool bGood = true;
	for (const Problem& P : All)
	{
		const Remark R = Says(T, P);
		std::printf("       %s: %s\n", R.Who.c_str(), R.Line.c_str());
		bGood = bGood && !R.Who.empty() && R.Line.size() > 10 && R.Line.find("  ") == std::string::npos && (R.Line.back() == '.' || R.Line.back() == '?');
	}
	Report("remarks: one for every fault", bGood);
	Report("remarks: four metres, one metre", Says(T, All[6]).Line.find("four metres short") != std::string::npos && Says(T, All[7]).Line.find("one metre short") != std::string::npos);
	Report("the hours: six in the evening is the first", Clock(0) == "18:00" && Clock(12) == "06:00" && Clock(6) == "00:00");
}
}  // namespace

int main()
{
	TestSky();
	TestGood();
	TestRopes();
	TestHands();
	TestPacks();
	TestSave();
	TestDesk();
	TestRemarks();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
