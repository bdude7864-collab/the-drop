// THE DROP - the mine breathes. While the lake under it fills, air is pushed up the old shaft; when the lake drains away through its siphon, air is drawn down. Plain logic, tested without
// the engine. Metres (depths grow downwards), seconds, newtons. Used in mission 3.1.
#pragma once

#include <vector>

namespace TD::Mission
{
class ShaftBreath
{
public:
	enum class Phase { Out, Still, In, Spent };

	struct Beam                      // one that lies loose across the shaft
	{
		double Depth = 0.0;
		double After = 0.0;          // s after the wind has turned
	};

	explicit ShaftBreath(std::vector<Beam> InBeams = std::vector<Beam>(), double InBottom = 118.0);

	void Turn();                     // he has come to where it stops
	void Again();                    // once more from the quiet before it
	void Tick(double Dt);

	Phase GetPhase() const { return Now; }
	double GetClock() const { return Clock; }
	double GetWind() const;                          // m/s, up is more than nothing
	double GetLean() const;                          // a strip of tissue: 1 stands straight up, -1 hangs and is pulled down
	double GetPush() const;                          // N on somebody who hangs in it, up is more than nothing
	double GetNote() const;                          // 0 to 1: the organ upstairs

	int GetCount() const { return static_cast<int>(Beams.size()); }
	double GetBeamDepth(int I) const;                // where that beam is now
	bool IsLoose(int I) const;                       // it has let go (and may be down by now)
	bool IsDown(int I) const;
	// Did one of them come through between these depths in the last frame?
	bool CameThrough(double From, double To) const;
	bool IsOver() const { return Now == Phase::Spent && Clock > 6.0; }

	static constexpr double StillFor = 9.0, InFor = 46.0;

private:
	double FallenFor(int I) const;                   // s since it let go; negative: not yet

	std::vector<Beam> Beams;
	double Bottom = 118.0;
	Phase Now = Phase::Out;
	double Clock = 0.0, All = 0.0, Step = 0.0;
};
}  // namespace TD::Mission
