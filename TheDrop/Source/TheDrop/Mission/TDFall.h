// THE DROP - how deep it is, by a stone and by counting; and how much rope that takes. Plain C++, tested offline (test_mission23.cpp).
#pragma once

namespace TD::Mission::Fall
{
constexpr double Gravity = 9.81;        // m/s2
constexpr double Sound = 343.0;         // m/s
constexpr double ForAnchors = 7.0;      // m of rope for two anchors and the edge
constexpr double ForKnot = 1.0;         // m below his feet: the knot in its end

double Seconds(double Metres);          // until it lands
double Heard(double Metres);            // until whoever let it go hears it land
double Metres(double HeardAfter);       // the other way round: what she works out
double RopeFor(double Drop);            // m
double Reach(double Rope);              // m: how far down he gets on so much of it
}  // namespace TD::Mission::Fall
