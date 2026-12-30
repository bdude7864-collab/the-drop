#include "Gear/TDPistolMoves.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
using namespace TD::Gear;
int main(int n, char** a)   // pic back|kept|draw|kick t t t ...
{
	for (int i = 2; i < n; ++i)
	{
		const double t = std::atof(a[i]);
		PistolPicture P;
		if (!std::strcmp(a[1], "draw")) { P = DrawAt(t); }
		else if (!std::strcmp(a[1], "kick")) { P.Gun = KickAt(t); }
		else { P = ReloadAt(t, !std::strcmp(a[1], "back")); }
		std::printf("%g %g %g %g %g %g %g %d %d %g %g %g %g %d %g %g %g\n", t, P.Gun.X, P.Gun.Y, P.Gun.Z, P.Gun.Pitch, P.Gun.Yaw, P.Gun.Roll, (int)P.From, (int)P.To, P.Way,
			P.ArcOut, P.ArcDown, P.Back, (int)P.Magazine, P.DownCm, P.Button, P.Slide);
	}
	const ReloadTimes K = TimesOf(!std::strcmp(a[1], "back"));
	std::fprintf(stderr, "catch %.2f clear %.2f meet %.2f home %.2f slide %.2f end %.2f\n", K.Catch, K.Clear, K.Meet, K.Home, K.SlideGo, K.End);
}
