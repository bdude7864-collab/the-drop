// THE DROP - where nobody can hear a word: signals on a whistle, as cavers in Britain use them. Plain C++17 (tested offline).
#pragma once

namespace TD::Mission
{
enum class Signal { None = 0, Stop = 1, Up = 2, Down = 3, RopeFree = 4, Unclear = 5, Help = 6 };

class Whistle
{
public:
	void Blow();                         // once
	Signal Tick(double Dt);              // the signal, once, when nothing more has come for a moment
	int GetBlasts() const { return Blasts; }
	bool IsOpen() const { return Blasts > 0; }

	static constexpr double Pause = 1.1;     // s after which a signal is over
	static constexpr double Shortest = 0.16; // s between two blasts; anything faster is one

private:
	int Blasts = 0;
	double Since = 0.0;
};
}  // namespace TD::Mission
