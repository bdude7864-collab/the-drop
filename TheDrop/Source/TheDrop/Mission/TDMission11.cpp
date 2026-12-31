#include "TDMission11.h"

#include <cmath>

namespace TD::Mission
{
void Bridge11::Help(std::vector<Cue>& Out, const char* Keys, const char* Pad)
{
	LastHelp = {CueKind::Prompt, Keys, Pad};
	HelpIn = T.RemindEvery;
	Out.push_back(LastHelp);
}

void Bridge11::Remind(std::vector<Cue>& Out, double Dt, const Input11& In)
{
	if (LastHelp.Text.empty())
	{
		return;
	}
	// going down, then up: whoever moves the right way has understood the text
	const double Way = Step == Step11::Down ? HelpZ - In.HarnessZ : In.HarnessZ - HelpZ;
	if (Step != Step11::Done && Way >= T.GettingOn)
	{
		HelpZ = In.HarnessZ;
		HelpIn = T.RemindEvery;
		return;
	}
	HelpIn -= Dt;
	if (HelpIn <= 0.0)
	{
		HelpIn = T.RemindEvery;
		Out.push_back(LastHelp);
	}
}

std::vector<Cue> Bridge11::Tick(double Dt, const Input11& In)
{
	std::vector<Cue> Out;
	Clock += Dt;
	if (In.bOnRope && In.HarnessZ < LowestZ)
	{
		LowestZ = In.HarnessZ;
	}
	const auto Go = [this, &In](Step11 Next) { Step = Next; Clock = 0.0; HelpZ = In.HarnessZ; };
	const Step11 Before = Step;
	switch (Step)
	{
	case Step11::Start:
		if (Clock >= T.StartDelay)
		{
			Out.push_back({CueKind::Radio, "M11_Moss_01", ""});
			Help(Out, "Hold E to let rope through and go down to the bottom chord",
				"Squeeze LT to let rope through and go down to the bottom chord");
			Go(Step11::Down);
		}
		break;
	case Step11::Down:
		AtChord = (In.bOnRope && In.HarnessZ <= T.DeckZ - T.ChordBelowDeck) ? AtChord + Dt : 0.0;
		if (AtChord >= T.ChordHold)
		{
			Out.push_back({CueKind::Radio, "M11_Eli_01", ""});
			Out.push_back({CueKind::Radio, "M11_Moss_02", ""});
			Help(Out, "Change over to climb: press F for each step, then hold F",
				"Change over to climb: press RT for each step, then hold RT");
			LowestZ = In.HarnessZ;
			Go(Step11::ChangeOver);
		}
		break;
	case Step11::ChangeOver:
		if (In.bOnRope && In.bOnAscenders && In.HarnessZ >= LowestZ + T.ClimbBeforeCollapse)
		{
			Out.push_back({CueKind::Collapse, "", ""});
			Go(Step11::Collapse);
		}
		break;
	case Step11::Collapse:
		if (Clock >= T.RadioAfterCollapse)
		{
			Out.push_back({CueKind::Radio, "M11_Moss_03", ""});
			Out.push_back({CueKind::Radio, "M11_Eli_02", ""});
			Out.push_back({CueKind::Radio, "M11_Moss_04", ""});
			Help(Out, "Climb. At the edge, press B to get over the lip",
				"Climb. At the edge, press RB to get over the lip");
			Go(Step11::Out);
		}
		break;
	case Step11::Out:
		if (In.HarnessZ >= T.DeckZ + T.OutAboveDeck)
		{
			Out.push_back({CueKind::Radio, "M11_Moss_05", ""});
			Help(Out, "Unclip with X and get to the van",
				"Hold X to unclip and get to the van");
			Out.push_back({CueKind::Done, "", ""});
			Go(Step11::Done);
		}
		break;
	case Step11::Done:
		if (!In.bOnRope && !bOffRope)
		{
			// off the rope: from here on the van is what he needs to hear about
			bOffRope = true;
			LastHelp = {CueKind::Prompt, "Walk to the van and hold E to get in", "Walk to the van and hold X to get in"};
			HelpIn = T.VanAfter;
		}
		break;
	}
	// nothing is said twice in one frame, and the collapse is left alone
	if (Step == Before && Step != Step11::Start && Step != Step11::Collapse)
	{
		Remind(Out, Dt, In);
	}
	return Out;
}

const char* StepName(Step11 S)
{
	switch (S)
	{
	case Step11::Start: return "start";
	case Step11::Down: return "down to the chord";
	case Step11::ChangeOver: return "change over and climb";
	case Step11::Collapse: return "Low Bank goes dark";
	case Step11::Out: return "climb out";
	case Step11::Done: return "done";
	}
	return "?";
}
}  // namespace TD::Mission
