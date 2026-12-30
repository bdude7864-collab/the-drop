// THE DROP - how cold Eli gets, and what it does to his hands: wet clothes, water, wind, moving, a stove. Plain C++17, no Unreal headers (tested
// offline).
#pragma once

#include <cstddef>
#include <cstdint>

namespace TD::Body
{
// What is round him at the moment.
struct ColdPlace
{
	double AirC = 9.0;           // degrees Celsius
	double WindKmh = 0.0;
	double WaterCm = 0.0;        // how deep he stands in water
	bool bRain = false;
	bool bStove = false;         // a burning camp stove within reach
	double Effort = 0.0;         // 0 he stands still, 1 he works as hard as he can
};

enum class ColdStage : uint8_t
{
	Fine,
	Shivering,
	Clumsy,
	Failing
};

struct ColdSave
{
	double CoreC = 37.0;
	double Wet = 0.0;
};

class Cold
{
public:
	void Tick(double Dt, const ColdPlace& Place);

	double GetCore() const;          // degrees Celsius, 33 to 37
	double GetWet() const;           // his clothes: 0 dry, 1 soaked
	ColdStage GetStage() const;
	double GetShiver() const;        // 0 to 1, smooth: how much he shivers
	double GetShake() const;         // 0 to 1: the shivering at this moment, it comes in waves
	double GetHandTime() const;      // 1 to 2.75: how many times as long everything takes that he does with his hands
	double GetRopeSpeed() const;     // 1 down to 0.55: how fast he works on the rope

	// How used to the cold he is, 0 to 5 (more or less is taken as 5 or 0).
	void SetTolerance(int Level);
	int GetTolerance() const;

	// Once for every change of the stage that he would say something about (rule 9). False: nothing new.
	bool TakeNews(ColdStage& Out);

	ColdSave Save() const;
	void Load(const ColdSave& From);
	void Reset();                    // dry and warm, as at the beginning; the tolerance stays

private:
	double ClampDouble(double Value, double Min, double Max) const;
	double SanitizeFinite(double Value, double Default) const;
	double AimShiver(double D) const;
	ColdStage StageFromCore(double C) const;
	double BorderForStage(ColdStage S) const;
	void NoteStageChange(ColdStage NewStage);
	void StepOnce(const ColdPlace& Place);

	double CoreC = 37.0;
	double Wet = 0.0;
	double Shiver = 0.0;
	double RestSecs = 0.0;
	uint64_t StepCount = 0;
	int Tolerance = 0;
	ColdStage Stage = ColdStage::Fine;
	bool bHasNews = false;
	ColdStage NewsStage = ColdStage::Fine;
	bool bHasLastGiven = false;
	ColdStage LastGivenStage = ColdStage::Fine;
	uint64_t GivenAt[4] = {};          // the step in which each stage was told last
	bool bGiven[4] = {};
};
} // namespace TD::Body
