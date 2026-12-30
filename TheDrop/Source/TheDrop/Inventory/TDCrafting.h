// THE DROP - crafting from scavenged parts. Plain C++17, no Unreal headers, so the rules are tested offline.
//
// Everything is scarce and capped (a full pocket means leaving things behind), and the four recipes pull on the same
// few resources, so every craft is a choice: rags and spirit make a med kit or a red flare, tape holds a lure or a pry
// spike together. Crafting takes real time with the world still running, and nothing is used up until it is done.
#pragma once

#include <array>
#include <cstdint>

namespace TD::Craft
{
enum class Item : std::uint8_t
{
	// scavenged
	Cloth,      // rags and torn clothing
	Alcohol,    // spirits and cleaning alcohol
	Tape,       // duct and electrical tape
	Blade,      // scrap blades and saw pieces
	Battery,    // lamp cells
	Parts,      // screws, springs, wire and fittings: the workbench runs on these
	Ammo,       // 9 mm rounds
	// crafted
	MedKit,     // dressings, antiseptic, strapping: treats one injury
	Lure,       // a flashing white light on a cell: draws Glims to where it lands
	RedFlare,   // spirit-soaked rag in a tin behind a red lens: light Glims can't see
	PrySpike,   // a blade bound to a steel offcut: forces a jammed cache or door, once
	// found, never made
	RescueFlare,   // a mine-rescue flare: its flame draws Glims from afar and drives one off up close
	RadioRelay,    // a radio relay: set down, it carries Moss's signal further down the hole
	Num
};

constexpr int NumItems = static_cast<int>(Item::Num);

// Most you can carry of each.
int Carry(Item What);
const char* ItemName(Item What);
bool IsCrafted(Item What);

struct Need
{
	Item What = Item::Cloth;
	int Count = 0;   // 0 = unused slot
};

struct Recipe
{
	Item Makes = Item::MedKit;
	std::array<Need, 3> Needs{};
	double Seconds = 4.0;    // hands busy, the world still running
	const char* Use = "";    // one line on what it's for
};

constexpr int NumRecipes = 4;
const std::array<Recipe, NumRecipes>& Recipes();
// The recipe that makes What, or nullptr.
const Recipe* RecipeFor(Item What);

// What you have, capped by Carry().
class Stock
{
public:
	// Adds up to the carry limit; returns how many went in.
	int Add(Item What, int Amount);
	// Takes Amount if there is that much; false (and nothing taken) if not.
	bool Take(Item What, int Amount);
	int Count(Item What) const;
	bool IsFull(Item What) const { return Count(What) >= Carry(What); }
	void Clear() { Have.fill(0); }

private:
	std::array<int, NumItems> Have{};
};

enum class Refusal : std::uint8_t
{
	None,
	MissingParts,   // not enough of something it needs
	Full,           // you already carry as many as you can of what it makes
	Busy            // already making something
};

const char* RefusalText(Refusal R);

// Whether you could make it now, and if not, why.
Refusal Check(const Stock& Have, const Recipe& R);
// How many of Need N you are short (0 = enough).
int Short(const Stock& Have, const Need& N);

// One craft at a time, over the recipe's time. Nothing is used up until the work is done; cancelling loses nothing.
class Work
{
public:
	Refusal Start(const Stock& Have, const Recipe& R);
	// Advances the work. Returns true on the call that finishes it: the parts are taken and the item added then
	// (re-checked first: if the stock no longer covers it, the work ends with nothing made and false).
	bool Tick(double Dt, Stock& Have);
	void Cancel() { Current = nullptr; Elapsed = 0.0; }

	bool IsBusy() const { return Current != nullptr; }
	const Recipe* GetRecipe() const { return Current; }
	double GetProgress() const;   // 0..1

private:
	const Recipe* Current = nullptr;
	double Elapsed = 0.0;
};
} // namespace TD::Craft
