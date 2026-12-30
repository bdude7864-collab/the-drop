// THE DROP - signals on a whistle, see the header.
#include "TDWhistle.h"

#include <algorithm>

namespace TD::Mission
{
void Whistle::Blow()
{
	if (Blasts > 0 && Since < Shortest) { return; }
	Blasts = std::min(Blasts + 1, 6);
	Since = 0.0;
}

Signal Whistle::Tick(double Dt)
{
	if (Blasts == 0) { return Signal::None; }
	Since += std::max(0.0, Dt);
	if (Since < Pause) { return Signal::None; }
	const Signal Out = static_cast<Signal>(Blasts);
	Blasts = 0;
	Since = 0.0;
	return Out;
}
}  // namespace TD::Mission
