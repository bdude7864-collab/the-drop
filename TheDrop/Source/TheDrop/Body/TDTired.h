// THE DROP - how tired, hungry and thirsty Eli gets, and what it does to him. Plain C++17, no Unreal headers (tested offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Body
{
// What he is doing at the moment.
struct TiredWork
{
	double Effort = 0.0;         // 0 he stands still, 1 he works as hard as he can
	double LoadKg = 8.0;         // what he carries
	bool bSitting = false;       // he sits down to rest
};

enum class TiredNews : uint8_t
{
	Spent,                       // out of breath
	Thirsty,
	Hungry,
	Sleepy
};

struct TiredSave
{
	double Breath = 1.0;
	double AwakeHours = 0.0;
	double Hunger = 0.0;
	double Thirst = 0.0;
};

class Tired
{
public:
	void Tick(double Dt, const TiredWork& Work);

	// Time that the game skips: he waits, or he sleeps.
	void Pass(double Hours, bool bAsleep);
	void Eat(double Share);          // 1 is a full meal
	void Drink(double Share);        // 1 is a full bottle

	double GetBreath() const;        // 0 spent, 1 rested
	double GetMost() const;          // 0.25 to 1: how far his breath comes back as things are
	bool IsSpent() const;            // he has to rest before he can go on (rule 5)
	double GetHunger() const;        // 0 to 1
	double GetThirst() const;        // 0 to 1
	double GetSleepiness() const;    // 0 to 1
	double GetAwakeHours() const;    // 0 to 72

	double GetBreathing() const;     // 0 to 1, smooth: how hard he can be heard breathing
	double GetClimbSpeed() const;    // 0.3825 to 1
	double GetHandTime() const;      // 1 to 1.6: how many times as long everything takes that he does with his hands
	double GetBlur() const;          // 0 to 1: how blurred he sees

	// The most important thing he would say something about and has not said yet (rule 9). False: nothing.
	bool TakeNews(TiredNews& Out);

	TiredSave Save() const;
	void Load(const TiredSave& From);
	void Reset();                    // rested, fed and awake for 0 hours, as at the beginning

private:
	static constexpr double StepSeconds = 0.25;
	static constexpr double StepTolerance = 1e-9;
	static constexpr int NumNews = 4;

	double Breath = 1.0;
	double AwakeHours = 0.0;
	double Hunger = 0.0;
	double Thirst = 0.0;
	bool bSpent = false;
	double Breathing = 0.0;
	double Rest = 0.0;
	bool bPending[NumNews] = {};
	double Cooldown[NumNews] = {};

	double ClampFinite(double Value, double Min, double Max) const;
	double GetBreathingAim() const;
	void AdvanceTime(double Seconds);
	void DoStep(const TiredWork& Work);
	void SetPending(int Index);
};
} // namespace TD::Body
