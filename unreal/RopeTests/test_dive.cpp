// THE DROP - the plan of a dive, without the engine.
#include "Mission/TDDive.h"

#include <cmath>
#include <cstdio>

using namespace TD::Dive;

namespace
{
	int Good = 0, Bad = 0;
	void Check(const char* Id, bool bOk, const char* What) { std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Id, What); (bOk ? Good : Bad)++; }
}

int main()
{
	const Passage P;
	Check("v_bar", std::fabs(Bar(14.0) - 2.4) < 1e-9 && Bar(-3.0) == 1.0, "2.4 bar at 14 m, and never less than one");
	Check("v_time", std::fabs(Minutes(P, false) - 20.0) < 1e-9 && Minutes(P, true) > 34.0 && Minutes(P, true) < 34.5, "twenty minutes with sight, thirty-four without");
	std::printf("   bailout %.0f l, lime %.0f min, oxygen %.0f l, line %.0f m\n", BailoutL(P), LimeMin(P), OxygenNeedL(P), LineNeedM(P));
	Check("v_gas", BailoutL(P) > 3200.0 && BailoutL(P) < 3400.0, "three thousand three hundred litres for one who is afraid");
	const Plan L = Least(P);
	std::printf("   least: %d small, %d large, %d oxygen, %d lime, %d reels, %.1f kg\n", L[Item::Small], L[Item::Large], L[Item::Oxygen], L[Item::Scrubber], L[Item::Reel], L.Weighs());
	Check("v_least", Judge(P, L).bOk && Judge(P, L).Lacks.empty(), "the least plan holds");
	Check("v_weight", L.Weighs() > 55.0 && L.Weighs() < 95.0, "and is more than two people carry in one go");
	bool bEach = true;
	for (int I = 0; I < static_cast<int>(Item::Count); ++I)
	{
		if (L.Has[I] == 0) { continue; }
		Plan Less = L;
		--Less.Has[I];
		bEach = bEach && !Judge(P, Less).bOk;
	}
	Check("v_none_too_many", bEach, "nothing in it can be left at home");
	Plan One = L;
	One[Item::Small] = 0; One[Item::Large] = 1;
	Check("v_one_cylinder", Judge(P, One).Lacks == "M41_Lacks_Gas" && Judge(P, One).Out == 0.0, "one cylinder for two is none");
	Plan Two = L;
	Two[Item::Small] = 0; Two[Item::Large] = 2;
	const Verdict V = Judge(P, Two);
	Check("v_out", !V.bOk && V.Out > 150.0 && V.Out < P.LengthM, "with one large one each they come near the end, not to it");
	Plan Line = L;
	Line[Item::Reel] = 2;
	Check("v_line_first", Judge(P, Line).Lacks == "M41_Lacks_Line", "two hundred metres of line for two hundred and forty of passage");
	Check("v_empty", Judge(P, Plan()).Lacks == "M41_Lacks_Line" && Plan().Weighs() == 0.0, "nothing at all lacks the line first");
	Passage Short;
	Short.LengthM = 60.0; Short.DepthM = 5.0;
	Check("v_short", Least(Short).Weighs() < 0.7 * L.Weighs() && Judge(Short, Least(Short)).bOk, "a short one costs less");
	Passage Deep = P;
	Deep.DepthM = 30.0;
	Check("v_deep", BailoutL(Deep) > 1.6 * BailoutL(P) && !Judge(Deep, L).bOk, "at thirty metres the same cylinders are not enough");
	Plan More = L;
	More[Item::Large] += 2;
	Check("v_more", Judge(P, More).bOk && More.Weighs() > L.Weighs() + 30.0, "more is never wrong, only heavy");
	{
		Plan Back;
		const bool bRead = Read(Write(L), Back);
		bool bSame = bRead;
		for (int I = 0; I < static_cast<int>(Item::Count); ++I) { bSame = bSame && Back.Has[I] == L.Has[I]; }
		Plan Kept = L;
		Check("v_kept", bSame && !Read("2-2-2", Kept) && !Read("1-2-3-4-5-6-x", Kept) && !Read("", Kept) && !Read("1-2-3-4-5-6-7-8", Kept) && Kept.Weighs() == L.Weighs(), "what they have goes into the save and comes back");
	}
	std::printf("dive: %d passed, %d failed\n", Good, Bad);
	return Bad == 0 ? 0 : 1;
}
