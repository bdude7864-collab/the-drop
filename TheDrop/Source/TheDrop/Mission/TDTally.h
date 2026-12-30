// THE DROP - chalk strokes in fives, as plain logic (no engine types), so it can be tested: four upright and the fifth across them.
#pragma once

namespace TD::Mission::Tally
{
struct Stroke
{
	double X = 0.0;          // cm from the first one's foot, to the right
	double Z = 0.0;          // cm up, its middle
	double Lean = 0.0;       // degrees off upright, to the right
	double Long = 9.0;       // cm
};

class Chalk
{
public:
	void Add() { if (Count < 60) { ++Count; } }
	void Rub() { Count = 0; }
	int Get() const { return Count; }
	int Fives() const { return Count / 5; }
	static Stroke Place(int Index);          // the Nth stroke, from 0

private:
	int Count = 0;
};
}  // namespace TD::Mission::Tally
