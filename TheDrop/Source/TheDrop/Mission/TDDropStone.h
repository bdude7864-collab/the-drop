// THE DROP - how deep is it? A stone, and somebody who listens. Plain logic (no engine types), so it can be tested. Metres, seconds.
#pragma once

namespace TD::Mission
{
constexpr double SoundIn = 341.0;                    // m/s, in the mild damp air of a mine

double StoneFalls(double Depth);                     // how long it is on its way down
double HeardAfter(double Depth);                     // and until one hears it: the sound has to come up again
double DepthFrom(double Heard);                      // the other way round, as Theo does it
bool GoodCount(double Counted, double Depth, double Within = 0.4);       // s: near enough to choose a rope by

// The bag of rope to take: the shortest that is long enough with a bit to spare, or -1 if none is.
int RopeFor(double Depth, const double* Lengths, int Count, double Spare = 8.0);
}  // namespace TD::Mission
