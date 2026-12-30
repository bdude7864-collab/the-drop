// THE DROP - looking a casualty over: questions in a fixed order, a tourniquet when it is needed, a band at the end. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Mission
{
enum class TriageAsk : std::uint8_t { Walking, Bleeding, Talking, Penetrating, Breathing, Done };

struct TriageFacts
{
	bool bWalks = false;
	bool bBleeds = false;          // badly
	bool bTalks = true;
	bool bPenetrating = false;     // hit through the chest or the belly
	bool bBreathes = true;
	double BleedMinutes = 6.0;     // so long until somebody who bleeds does not answer any more, 0.5 to 60
};

class Triage
{
public:
	Triage();

	void Begin(const TriageFacts& Facts);

	// bAsking: he looks the casualty over. bPressing: he puts the tourniquet on.
	void Tick(double Dt, bool bAsking, bool bPressing);

	TriageAsk GetAsk() const;              // the question he is at; Done when there is none left
	double GetAsking() const;              // 0 to 1: how far he is with this question
	bool TakeAnswer(TriageAsk& Out, bool& bYes);   // the oldest answer that has not been told yet
	bool NeedsHands() const;               // it bleeds, he has seen it, and the tourniquet is not on
	double GetPressing() const;            // 0 to 1 of the tourniquet
	bool IsBleeding() const;
	double GetStrength() const;            // 1 as well as they can be, 0 they do not answer any more
	int GetRightBand() const;              // 1 red, 2 yellow, 3 green, 0 not breathing
	void SetBand(int Band);                // 1 to 3, or 0: takes it off. Anything else is ignored
	int GetBand() const;                   // 0: none yet

private:
	struct Told
	{
		TriageAsk What = TriageAsk::Walking;
		bool bWasYes = false;
	};
	static constexpr std::size_t MaxTold = 8;

	void Step(bool bAsking, bool bPressing);
	void Answer();

	TriageFacts Has;
	TriageAsk At = TriageAsk::Walking;
	double Rest = 0.0;
	double Asked = 0.0;          // s of this question
	double Turned = 0.0;         // 0 to 1 of the tourniquet
	double Strength = 1.0;
	bool bBleedsNow = false;
	bool bSeen = false;          // he knows that it bleeds
	int OnWrist = 0;
	Told Waiting[MaxTold];
	std::size_t First = 0;
	std::size_t Count = 0;
};
} // namespace TD::Mission
