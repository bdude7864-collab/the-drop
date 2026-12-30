// THE DROP - where to put a notebook before one climbs over an edge at which people wait who open every bag (mission 2.8). Plain C++17 (tested offline).
#pragma once

namespace TD::Mission
{
enum class Hidden { Nowhere = 0, Helmet, Sock, Case, Crack };        // Nowhere: it is still in his jacket
enum class Original { Taken, Kept, Below };                          // what becomes of it: they have it; he has it; it lies in the wall, and the hole is shut

Original BecomesOf(Hidden Where);
const char* HiddenName(Hidden Where);
}  // namespace TD::Mission
