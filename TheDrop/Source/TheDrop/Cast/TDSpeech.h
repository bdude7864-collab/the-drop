// THE DROP - how the mouth moves while somebody says a line, worked out from its spelling. Plain C++17, no Unreal headers
// (tested offline: unreal/RopeTests/test_speech.cpp).
//
// There are no recordings yet. Letters are close enough: what the eye notices is that the lips meet on m, b and p, that they
// go round on oo and w, and that the mouth rests where the speaker breathes.
#pragma once

#include <cstdint>

namespace TD::Cast
{
// How far each part of the mouth has moved, 0 to 1. All zero is a mouth at rest.
struct MouthPose
{
	double Open = 0.0;      // the jaw drops
	double Round = 0.0;     // lips pushed forward: oo, w
	double Wide = 0.0;      // corners drawn out: ee, s
	double Shut = 0.0;      // lips pressed together: m, b, p
	double Bite = 0.0;      // lower lip under the upper teeth: f, v
};

struct SpeechSpec
{
	double VowelSeconds = 0.130;
	double ConsonantSeconds = 0.065;
	double SpaceSeconds = 0.045;      // between two words
	double CommaSeconds = 0.280;
	double StopSeconds = 0.550;
	double SettleSeconds = 0.090;     // the mouth closes and opens this fast round a pause
	double Unstressed = 0.70;         // the later vowels of a word are this much smaller than its first
};

class Speech
{
public:
	SpeechSpec Spec;

	// Starts a line from its beginning. Utf8 may be null. Seconds > 0: the line is to last this long, as far as people can
	// talk that slowly or fast (0.6 to 1.6 times its own length).
	void Say(const char* Utf8, double Seconds = 0.0);
	// Breaks off: the mouth goes back to rest from where it is.
	void Stop();
	void Tick(double Dt);
	const MouthPose& Get() const { return Pose; }
	// From Say until the line is over.
	bool IsTalking() const { return Count > 0 && Time < Length; }
	// How long the whole line takes.
	double GetSeconds() const { return Length; }

private:
	static constexpr int MaxParts = 640;   // sounds and pauses

	struct Sound
	{
		double Start = 0.0;
		double End = 0.0;
		float Strength = 1.f;
		std::uint8_t Shape = 0;
		bool bAfterPause = false;      // a breath before it, not only the gap between two words
	};

	struct Word;                       // reads one word's letters
	void AddWord(Word W, int Pause);
	void AddSound(int Shape, double Strength, double Seconds, int Pause);
	MouthPose ShapeOf(int Index) const;
	MouthPose At(double T) const;

	MouthPose Pose;
	Sound Sounds[MaxParts];
	int Count = 0;
	int Parts = 0;                     // with the pauses
	double Time = 0.0;
	double Length = 0.0;
	double Settle = 0.0;

	MouthPose Left;                    // where a line that was broken off left the mouth
	double Closing = -1.0;             // and for how long it has been closing since
};
} // namespace TD::Cast
