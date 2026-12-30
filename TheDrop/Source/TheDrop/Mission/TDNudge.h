// THE DROP - notices when he gets nowhere, and says when a word of help is due. Plain C++17, no Unreal headers (tested offline).
#pragma once

namespace TD::Mission
{
struct NudgePlan
{
	double First = 75.0;               // s without getting anywhere until the first word
	double Again = 60.0;               // s until the next, clearer one
	int Levels = 3;                    // how many words there are for a step, 1 to 5
	double NearerCm = 150.0;           // nearer to the goal by this much than ever before: he gets somewhere
	double Walking = 0.5;              // how much of the time counts while he walks about, 0 to 1
};

class Nudge
{
public:
	void Begin(const NudgePlan& Plan);
	void Step(int Id);                                                    // the mission is at this step now
	void Did();                                                           // he has done something that counts
	int Tick(double Dt, double GoalCm, double SpeedCmS, bool bBusy);      // 0: nothing, else the level of the word that is due now
	double GetWaiting() const;                                            // s that have counted since he last got somewhere
	int GetLevel() const;                                                 // the last word of this step, 0: none yet
	double GetNearest() const;                                            // cm, how near he has come to the goal in this step, -1: not known

private:
	NudgePlan m_Plan;
	int m_StepId = 0;
	bool m_HasStep = false;
	double m_Waiting = 0.0;
	int m_Level = 0;
	double m_Nearest = -1.0;
};
} // namespace TD::Mission
