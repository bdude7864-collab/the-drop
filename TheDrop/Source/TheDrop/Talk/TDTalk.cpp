// THE DROP - how a conversation runs. See TDTalk.h.
#include "TDTalk.h"

#include <algorithm>

namespace TD::Talk
{
namespace
{
constexpr int TalkMaxSteps = 200;
}

double ReadingSeconds(int Characters)
{
	// about 17 characters a second, with a moment to find the line and never a flash or an age
	return std::clamp(1.2 + 0.06 * std::max(0, Characters), 1.6, 9.0);
}

bool Runner::Go(int To)
{
	if (To < 0 || To >= Num || ++Steps > TalkMaxSteps)
	{
		At = -1;
		Pick = -1;
		State = Phase::Idle;
		Pending = Event::Ended;
		return false;
	}
	At = To;
	Pick = -1;
	State = Phase::Line;
	Left = std::max(0.0, Lines[At].Seconds);
	Pending = Event::NewLine;
	return true;
}

bool Runner::Start(const Line* InLines, int InNum, int First)
{
	if (InLines == nullptr || First < 0 || First >= InNum)
	{
		return false;
	}
	Lines = InLines;
	Num = InNum;
	Steps = 0;
	return Go(First);
}

Event Runner::Tick(double Dt)
{
	if (Pending != Event::None)
	{
		const Event Out = Pending;
		Pending = Event::None;
		return Out;
	}
	if (State == Phase::Idle || State == Phase::Choosing)
	{
		return Event::None;
	}
	Left -= Dt;
	if (Left > 0.0)
	{
		return Event::None;
	}
	if (State == Phase::Line)
	{
		if (Lines[At].NumChoices > 0)
		{
			State = Phase::Choosing;
			return Event::None;
		}
		Go(Lines[At].Next);
	}
	else   // Reply: Eli has said it
	{
		Go(Lines[At].ChoiceNext[Pick]);
	}
	const Event Out = Pending;
	Pending = Event::None;
	return Out;
}

bool Runner::Choose(int Index)
{
	if ((State != Phase::Line && State != Phase::Choosing) || At < 0 || Index < 0 || Index >= Lines[At].NumChoices
		|| Index >= MaxChoices)
	{
		return false;
	}
	Pick = Index;
	State = Phase::Reply;
	Left = std::max(0.0, Lines[At].ChoiceSeconds[Index]);
	Pending = Event::Replying;
	return true;
}

bool Runner::Skip()
{
	if (State == Phase::Reply)
	{
		Left = 0.0;
		return true;
	}
	if (State == Phase::Line && Lines[At].NumChoices == 0)
	{
		Left = 0.0;
		return true;
	}
	return false;
}

void Runner::Stop()
{
	if (State != Phase::Idle)
	{
		At = -1;
		Pick = -1;
		State = Phase::Idle;
		Pending = Event::Ended;
	}
}
} // namespace TD::Talk
