// THE DROP - ninety metres of rope and the bag on its end, cut at the top (mission 2.8): when it is where, what one hears of it, and what it does to somebody who stands there.
// Plain C++17 (tested offline). Metres, seconds, from the moment of the cut.
#pragma once

namespace TD::Mission
{
double FallenAfter(double Seconds);                  // m that the bag has fallen, with the air against it
double FallTakes(double Metres);                     // s until it is there
enum class Blow { None, Grazed, Struck };
// Away: m from the foot of the line when it lands. Under something: a doorway, a car, the shelter.
Blow BlowAt(double Away, bool bUnderSomething);
}  // namespace TD::Mission
