// THE DROP - what can be read by which light, as plain logic (no engine types), so it can be tested. Ink on wet paper is lost when the lamp comes straight back off the
// page. Writing without ink, pressed into paper or scratched into oak, is only there when the light comes from the side: every light that comes from the front drowns it.
#pragma once

#include <vector>

namespace TD::Mission::Relief
{
struct Light
{
	double Elevation = 90.0;     // degrees over the surface, seen from the place one reads: 90 straight above it, 0 along it
	double Lux = 0.0;            // that it would give a surface facing it there
	double Mirror = 90.0;        // degrees between the eye and the way this light would go on if the surface were a mirror
};

enum class Kind { Ink, Pressed };
enum class Why { Fine, Dark, Glare, Flat, Shaken };

constexpr double Slope = 5.0;         // degrees: the flanks of a letter that a pen has pressed into the sheet below
constexpr double Enough = 0.22;       // the contrast from which one can read
constexpr double Darkest = 1.2;       // lux on the page: a camera held still for a second can do with that

double Falls(const std::vector<Light>& On);                              // lux that arrive on the surface
double Contrast(const std::vector<Light>& On, double SlopeDeg = Slope);  // of a letter without ink, 0 to 1
double Glare(const std::vector<Light>& On);                              // how much of the page is lamp, 0 to 1
Why Read(Kind What, const std::vector<Light>& On);

// Holding still for as long as the picture takes: how far the view may turn (degrees) and he may shift (cm).
struct Hold
{
	double Turned = 0.0;
	double Moved = 0.0;
	bool IsStill() const { return Turned <= 7.0 && Moved <= 14.0; }
};
}  // namespace TD::Mission::Relief
