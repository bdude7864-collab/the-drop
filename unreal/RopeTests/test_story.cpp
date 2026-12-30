// What can be said on television: TD::Story.
#include "Mission/TDStory.h"

#include <cstdio>
#include <string>

using namespace TD::Story;
using TD::Mission::Evidence::Item;
using TD::Mission::Evidence::Set;
using TD::Mission::Evidence::Worth;

static int Passed = 0, Failed = 0;
static void Check(const char* Name, bool bGood, const char* What)
{
	std::printf("[%s] %s  %s\n", bGood ? "PASS" : "FAIL", Name, What);
	(bGood ? Passed : Failed)++;
}

static Set Brought(Worth Pages, Worth Rail)
{
	Set S;
	S.Give(Item::Last, Pages);
	S.Give(Item::Pressed, Pages);
	S.Give(Item::Names, Rail);
	return S;
}

// how many ways there are to make all three stand
static int Ways(const Table& Begin)
{
	int N = 0;
	const auto All = [](int I) { return static_cast<Thing>(I); };
	for (int A = 0; A < Things; ++A) { for (int B = A + 1; B < Things; ++B)
	{
		Table T = Begin;
		if (T.Lay(Sentence::Drains, All(A), All(B)) != Verdict::Stands) { continue; }
		for (int C = 0; C < Things; ++C) { for (int D = C + 1; D < Things; ++D)
		{
			Table U = T;
			if (U.Lay(Sentence::Knew, All(C), All(D)) != Verdict::Stands) { continue; }
			for (int E = 0; E < Things; ++E) { for (int F = E + 1; F < Things; ++F) { N += U.Judge(Sentence::Hides, All(E), All(F)) == Verdict::Stands ? 1 : 0; } }
		} }
	} }
	return N;
}

int main()
{
	{
		Table T;
		T.Bring(Brought(Worth::Photographed, Worth::Photographed));
		Check("s_two_hands", T.Lay(Sentence::Drains, Thing::Core, Thing::Slate) == Verdict::Stands, "the rock says it and she says it: that holds");
		Check("s_her_twice", T.Judge(Sentence::Knew, Thing::Notebook, Thing::Notebook) == Verdict::Twice, "one page is not two pages");
		Table U;
		Check("s_only_her", U.Judge(Sentence::Drains, Thing::Notebook, Thing::Slate) == Verdict::OnlyUs, "that is her and her again, and she sits here");
		Check("s_their_own", U.Judge(Sentence::Knew, Thing::Gauge, Thing::Bolt) == Verdict::SameHand, "both are Carrick's: he explains the one with the other");
		Check("s_nothing", U.Judge(Sentence::Knew, Thing::Core, Thing::Bolt) == Verdict::SaysNothing, "the rock does not know who knew");
		Check("s_us", U.Judge(Sentence::Hides, Thing::Rope, Thing::Film) == Verdict::OnlyUs, "a cut rope and a film of theirs: they could have made both");
		Check("s_missing", U.Judge(Sentence::Hides, Thing::Count, Thing::Film) == Verdict::Missing && U.Doubts() == 0, "a place with nothing on it is no mistake");
	}
	{
		Table T;
		Check("s_lay", T.Lay(Sentence::Drains, Thing::Notebook, Thing::Gauge) == Verdict::Stands && T.Standing() == 1 && T.IsUsed(Thing::Gauge), "the best two under the first sentence");
		Check("s_used", T.Lay(Sentence::Knew, Thing::Gauge, Thing::Report) == Verdict::Twice && T.Standing() == 1 && T.Doubts() == 1, "and then they are gone for the second");
		Check("s_still", T.CanStillStand(Sentence::Knew), "but it can still be done: his bolt and the inspector");
		Check("s_second", T.Lay(Sentence::Knew, Thing::Bolt, Thing::Report) == Verdict::Stands, "his bolt, put there before, and a page a hundred and thirty years old");
		Check("s_third", T.Lay(Sentence::Hides, Thing::Paper, Thing::Rope) == Verdict::Stands && T.Standing() == 3, "a paper of the city's and a knife");
		T.Clear(Sentence::Drains);
		Check("s_clear", T.Standing() == 2 && !T.IsUsed(Thing::Gauge), "what is taken up again is free");
		Check("s_again", T.Lay(Sentence::Hides, Thing::Film, Thing::Paper) == Verdict::Stands && T.Get(Sentence::Hides).A == Thing::Film, "one of the two may be changed for another");
	}
	{
		Table T;
		T.Bring(Brought(Worth::Copied, Worth::None));
		Check("s_copied", T.From(Thing::Report) == Hand::Us && !T.Has(Thing::Names), "copied by hand it is their own word, and the rail was never looked at");
		Check("s_copied_holds", T.Judge(Sentence::Knew, Thing::Report, Thing::Bolt) == Verdict::Stands && T.Judge(Sentence::Knew, Thing::Report, Thing::Notebook) == Verdict::OnlyUs, "it still holds beside his bolt, not beside her book");
		Check("s_copied_enough", Ways(T) > 0, "even then all three can stand");
		T.Bring(Set());
		Check("s_none", !T.Has(Thing::Report) && Ways(T) > 0, "and without anything from Old Low Bank too");
		Set Half;
		Half.Give(Item::Last, Worth::Photographed);
		T.Bring(Half);
		Check("s_half", !T.Has(Thing::Report), "a last page without what was pressed on to it says nothing");
		Set Board;
		Board.Give(Item::Tallies, Worth::Photographed);
		T.Bring(Board);
		Check("s_board", T.Has(Thing::Names) && T.From(Thing::Names) == Hand::Dead, "nineteen tallies do instead of nineteen names");
	}
	{
		Table T;
		T.SetReadable(Thing::Notebook, false);
		Check("s_unreadable", T.Judge(Sentence::Drains, Thing::Notebook, Thing::Core) == Verdict::Unreadable && Ways(T) > 0, "what she cannot read nobody can");
		const int All = Ways(Table());
		Check("s_a_puzzle", All >= 12 && All <= 90, "there is more than one way, and most ways do not work");
		std::printf("   %d ways with everything\n", All);
	}
	Check("s_rake", Rake(12.0) > 0.9 && Rake(45.0) < 0.3 && Rake(3.0) < 0.35 && Rake(0.0) == 0.0 && Rake(90.0) < 0.01, "from the side the lines throw a shadow, from the front they do not");
	{
		int Last = 0;
		bool bGrows = true;
		for (int S = 0; S < 200; ++S) { bGrows &= Crowd(S) >= Last; Last = Crowd(S); }
		Check("s_crowd", Crowd(0.0) == 3 && Crowd(20.0) < 7 && bGrows && Crowd(130.0) >= 30 && Last <= 32, "three people, and after two minutes thirty");
	}
	{
		Table T, U;
		T.Lay(Sentence::Drains, Thing::Core, Thing::Gauge);
		T.Lay(Sentence::Knew, Thing::Bolt, Thing::Report);
		T.Lay(Sentence::Hides, Thing::Paper, Thing::Rope);
		Check("s_write", T.Write() == "core+gauge|bolt+report|paper+rope" && U.Read(T.Write()) && U.Standing() == 3 && U.Get(Sentence::Knew).B == Thing::Report, "what lay on the table is known at the stall");
		Check("s_read_bad", !U.Read("") && !U.Read("core+gauge") && !U.Read("core+gauge|bolt|paper+rope") && !U.Read("core+bolt|bolt+report|paper+rope") && !U.Read("core+gauge|bolt+report|paper+rope|x+y") && !U.Read("core|gauge+x|y+z") && U.Standing() == 3, "and a line that makes no sense changes nothing");
	}
	bool bNames = true;
	for (int I = 0; I < Things; ++I) { bNames &= std::string(Name(static_cast<Thing>(I))) != "nothing"; }
	Check("s_names", bNames && std::string(Name(Sentence::Hides)) == "hides" && std::string(Name(Thing::Count)) == "nothing", "all of them have names");
	std::printf("story: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
