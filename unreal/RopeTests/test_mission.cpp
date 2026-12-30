// THE DROP - mission 1.1 tests: the bridge job's steps, in order, and what each one waits for.
#include "../Source/TheDrop/Mission/TDMission11.h"

#include <cstdio>

using namespace TD::Mission;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

// Runs Seconds at 60 Hz with the same input; counts the cues of one kind.
int Run(Bridge11& B, double Seconds, const Input11& In, CueKind Kind, std::vector<Cue>* All = nullptr)
{
	int N = 0;
	for (double T = 0.0; T < Seconds; T += 1.0 / 60.0)
	{
		for (const Cue& C : B.Tick(1.0 / 60.0, In))
		{
			N += C.Kind == Kind;
			if (All != nullptr) { All->push_back(C); }
		}
	}
	return N;
}

void TestOrder()
{
	Bridge11 B;
	Input11 Hang{true, false, 28.5};
	Report("m_start_radio", Run(B, 2.5, Hang, CueKind::Radio) == 1 && B.GetStep() == Step11::Down, "Moss comes on after 2 s");
	Report("m_not_at_chord", (Run(B, 5.0, Hang, CueKind::Radio), B.GetStep() == Step11::Down), "28.5 m is not the chord");
	Input11 Chord{true, false, 25.3};
	Run(B, 1.0, Chord, CueKind::Radio);
	Report("m_chord_hold", B.GetStep() == Step11::Down, "1 s at the chord is not enough");
	std::vector<Cue> Cues;
	const int Lines = Run(B, 1.5, Chord, CueKind::Radio, &Cues);
	Report("m_bolts_counted", Lines == 2 && B.GetStep() == Step11::ChangeOver && Cues.front().Text == "M11_Eli_01",
	       "Eli reports, Moss calls him up");
	Input11 UpOnDescender{true, false, 27.5};
	Report("m_needs_ascenders", Run(B, 2.0, UpOnDescender, CueKind::Collapse) == 0, "no collapse on the descender");
	Input11 Climbed{true, true, 26.0};
	Report("m_not_far_enough", Run(B, 1.0, Climbed, CueKind::Collapse) == 0, "0.7 m up is not enough");
	Input11 Higher{true, true, 26.9};
	Report("m_collapse", Run(B, 0.1, Higher, CueKind::Collapse) == 1 && B.GetStep() == Step11::Collapse, "1.6 m up: Low Bank goes");
	Report("m_radio_after", Run(B, 3.0, Higher, CueKind::Radio) == 0 && Run(B, 1.5, Higher, CueKind::Radio) == 3,
	       "three lines four seconds after");
	Input11 UnderEdge{true, true, 29.4};
	Report("m_under_edge", (Run(B, 2.0, UnderEdge, CueKind::Done), B.GetStep() == Step11::Out), "under the lip is not out");
	Input11 OnDeck{true, true, 31.3};
	Report("m_done", Run(B, 0.1, OnDeck, CueKind::Done) == 1 && B.GetStep() == Step11::Done, "standing on the walkway");
	Report("m_done_once", Run(B, 3.0, OnDeck, CueKind::Done) == 0, "nothing after done");
	// every prompt names the pad's buttons as well as the keys (review, Dec 14: "press B" on a pad is the wrong button)
	Bridge11 P;
	std::vector<Cue> All;
	Run(P, 2.5, Hang, CueKind::Prompt, &All);
	Run(P, 2.5, Chord, CueKind::Prompt, &All);
	Run(P, 0.5, Higher, CueKind::Prompt, &All);
	Run(P, 4.5, Higher, CueKind::Prompt, &All);
	Run(P, 0.5, OnDeck, CueKind::Prompt, &All);
	int Prompts = 0, WithPad = 0;
	for (const Cue& C : All)
	{
		if (C.Kind == CueKind::Prompt)
		{
			++Prompts;
			WithPad += !C.PadText.empty() && C.PadText != C.Text;
		}
	}
	Report("m_pad_prompts", Prompts == 4 && WithPad == 4, "four prompts, each with its own pad wording");
}
}  // namespace

int main()
{
	TestOrder();
	std::printf("mission: %d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
