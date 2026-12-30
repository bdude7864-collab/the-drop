// THE DROP - where the notebook goes, see the header.
#include "TDHiding.h"

namespace TD::Mission
{
Original BecomesOf(Hidden Where)
{
	switch (Where)
	{
	case Hidden::Sock: return Original::Kept;        // nobody puts his hand into those
	case Hidden::Crack: return Original::Below;      // as she did
	case Hidden::Helmet:                             // "Helmet off, please."
	case Hidden::Case:                               // the first thing they open
	case Hidden::Nowhere: break;
	}
	return Original::Taken;
}

const char* HiddenName(Hidden Where)
{
	switch (Where)
	{
	case Hidden::Helmet: return "helmet";
	case Hidden::Sock: return "sock";
	case Hidden::Case: return "case";
	case Hidden::Crack: return "crack";
	case Hidden::Nowhere: break;
	}
	return "nowhere";
}
}  // namespace TD::Mission
