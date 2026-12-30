// THE DROP - crafting rules. See TDCrafting.h.
#include "TDCrafting.h"

#include <algorithm>

namespace TD::Craft
{
int Carry(Item What)
{
	switch (What)
	{
	case Item::Battery: return 4;
	case Item::Parts: return 999;     // workbench currency, never capped
	case Item::Ammo: return 15;       // a magazine and a half
	case Item::MedKit: return 2;
	case Item::PrySpike: return 2;
	case Item::RescueFlare: return 2;
	case Item::RadioRelay: return 3;
	case Item::Num: return 0;
	default: return 3;
	}
}

const char* ItemName(Item What)
{
	switch (What)
	{
	case Item::Cloth: return "Cloth";
	case Item::Alcohol: return "Alcohol";
	case Item::Tape: return "Tape";
	case Item::Blade: return "Blade";
	case Item::Battery: return "Battery";
	case Item::Parts: return "Parts";
	case Item::Ammo: return "9mm rounds";
	case Item::MedKit: return "Med kit";
	case Item::Lure: return "Lure";
	case Item::RedFlare: return "Red flare";
	case Item::PrySpike: return "Pry spike";
	case Item::RescueFlare: return "Rescue flare";
	case Item::RadioRelay: return "Radio relay";
	default: return "";
	}
}

bool IsCrafted(Item What)
{
	return What >= Item::MedKit && What < Item::Num;
}

const std::array<Recipe, NumRecipes>& Recipes()
{
	// Rags and spirit are wanted by both the med kit and the flare; tape by both the lure and the spike.
	static const std::array<Recipe, NumRecipes> All = {{
		{Item::MedKit, {{{Item::Cloth, 2}, {Item::Alcohol, 1}, {}}}, 5.0,
			"Clean and dress a cut, strap a sprain, splint a break: treats one injury"},
		{Item::Lure, {{{Item::Battery, 1}, {Item::Tape, 1}, {Item::Parts, 2}}}, 4.0,
			"A bulb that flashes white for 40 s where it lands: Glims go to the light"},
		{Item::RedFlare, {{{Item::Alcohol, 1}, {Item::Cloth, 1}, {Item::Parts, 1}}}, 4.0,
			"Burns red for 90 s: light to work by that Glims can't see (looters can)"},
		{Item::PrySpike, {{{Item::Blade, 1}, {Item::Tape, 1}, {Item::Parts, 1}}}, 3.0,
			"Forces a jammed cache or door; it bends doing it"},
	}};
	return All;
}

const Recipe* RecipeFor(Item What)
{
	for (const Recipe& R : Recipes())
	{
		if (R.Makes == What)
		{
			return &R;
		}
	}
	return nullptr;
}

int Stock::Add(Item What, int Amount)
{
	if (What >= Item::Num || Amount <= 0)
	{
		return 0;
	}
	int& N = Have[static_cast<int>(What)];
	const int Took = std::clamp(Carry(What) - N, 0, Amount);
	N += Took;
	return Took;
}

bool Stock::Take(Item What, int Amount)
{
	if (What >= Item::Num || Amount < 0 || Have[static_cast<int>(What)] < Amount)
	{
		return false;
	}
	Have[static_cast<int>(What)] -= Amount;
	return true;
}

int Stock::Count(Item What) const
{
	return What < Item::Num ? Have[static_cast<int>(What)] : 0;
}

const char* RefusalText(Refusal R)
{
	switch (R)
	{
	case Refusal::MissingParts: return "Not enough to make it";
	case Refusal::Full: return "Can't carry any more";
	case Refusal::Busy: return "Hands are busy";
	default: return "";
	}
}

int Short(const Stock& Have, const Need& N)
{
	return N.Count > 0 ? (std::max)(0, N.Count - Have.Count(N.What)) : 0;
}

Refusal Check(const Stock& Have, const Recipe& R)
{
	if (Have.IsFull(R.Makes))
	{
		return Refusal::Full;
	}
	for (const Need& N : R.Needs)
	{
		if (Short(Have, N) > 0)
		{
			return Refusal::MissingParts;
		}
	}
	return Refusal::None;
}

Refusal Work::Start(const Stock& Have, const Recipe& R)
{
	if (Current != nullptr)
	{
		return Refusal::Busy;
	}
	const Refusal Why = Check(Have, R);
	if (Why == Refusal::None)
	{
		Current = &R;
		Elapsed = 0.0;
	}
	return Why;
}

bool Work::Tick(double Dt, Stock& Have)
{
	if (Current == nullptr)
	{
		return false;
	}
	Elapsed += (std::max)(0.0, Dt);
	if (Elapsed < Current->Seconds)
	{
		return false;
	}
	const Recipe& R = *Current;
	Cancel();
	if (Check(Have, R) != Refusal::None)
	{
		return false;
	}
	for (const Need& N : R.Needs)
	{
		if (N.Count > 0)
		{
			Have.Take(N.What, N.Count);
		}
	}
	Have.Add(R.Makes, 1);
	return true;
}

double Work::GetProgress() const
{
	return Current != nullptr && Current->Seconds > 0.0 ? std::clamp(Elapsed / Current->Seconds, 0.0, 1.0) : 0.0;
}
} // namespace TD::Craft
