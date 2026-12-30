#include "TDMission11.h"

namespace TD::Mission
{
std::vector<Cue> Bridge11::Tick(double Dt, const Input11& In)
{
	std::vector<Cue> Out;
	Clock += Dt;
	if (In.bOnRope && In.HarnessZ < LowestZ)
	{
		LowestZ = In.HarnessZ;
	}
	const auto Go = [this](Step11 Next) { Step = Next; Clock = 0.0; };
	switch (Step)
	{
	case Step11::Start:
		if (Clock >= T.StartDelay)
		{
			Out.push_back({CueKind::Radio, "M11_Moss_01", ""});
			Out.push_back({CueKind::Prompt, "Hold E to let rope through and go down to the bottom chord",
				"Squeeze LT to let rope through and go down to the bottom chord"});
			Go(Step11::Down);
		}
		break;
	case Step11::Down:
		AtChord = (In.bOnRope && In.HarnessZ <= T.DeckZ - T.ChordBelowDeck) ? AtChord + Dt : 0.0;
		if (AtChord >= T.ChordHold)
		{
			Out.push_back({CueKind::Radio, "M11_Eli_01", ""});
			Out.push_back({CueKind::Radio, "M11_Moss_02", ""});
			Out.push_back({CueKind::Prompt, "Change over to climb: press F for each step, then hold F",
				"Change over to climb: press RT for each step, then hold RT"});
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
			Out.push_back({CueKind::Prompt, "Climb. At the edge, press B to get over the lip",
				"Climb. At the edge, press RB to get over the lip"});
			Go(Step11::Out);
		}
		break;
	case Step11::Out:
		if (In.HarnessZ >= T.DeckZ + T.OutAboveDeck)
		{
			Out.push_back({CueKind::Radio, "M11_Moss_05", ""});
			Out.push_back({CueKind::Prompt, "Unclip with X and get to the van",
				"Hold X to unclip and get to the van"});
			Out.push_back({CueKind::Done, "", ""});
			Go(Step11::Done);
		}
		break;
	case Step11::Done:
		break;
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
