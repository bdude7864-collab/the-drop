// THE DROP - see TDTired.h. Drafted by Qwen on the second laptop, checked against unreal/RopeTests/test_tired.cpp and mended by Claude (Dec 22, 2026).
// UTDTiredComponent feeds it.
#include "TDTired.h"

#include <algorithm>
#include <cmath>

namespace TD::Body
{
	double Tired::ClampFinite(double Value, double Min, double Max) const
	{
		if (!std::isfinite(Value))
		{
			return Min;
		}
		if (Value < Min)
		{
			return Min;
		}
		if (Value > Max)
		{
			return Max;
		}
		return Value;
	}

	double Tired::GetBreathingAim() const
	{
		const double BreathValue = ClampFinite(Breath, 0.0, 1.0);
		return ClampFinite((0.75 - BreathValue) / 0.75, 0.0, 1.0);
	}

	void Tired::AdvanceTime(double Seconds)
	{
		for (int I = 0; I < NumNews; ++I)
		{
			if (Cooldown[I] > 0.0)
			{
				Cooldown[I] -= Seconds;
				if (Cooldown[I] < 0.0)
				{
					Cooldown[I] = 0.0;
				}
			}
		}
	}

	void Tired::SetPending(int Index)
	{
		if (Index >= 0 && Index < NumNews)
		{
			bPending[Index] = true;
		}
	}

	void Tired::DoStep(const TiredWork& Work)
	{
		AdvanceTime(StepSeconds);

		double Effort = Work.Effort;
		if (!std::isfinite(Effort))
		{
			Effort = 0.0;
		}
		Effort = ClampFinite(Effort, 0.0, 1.0);

		double LoadKg = Work.LoadKg;
		if (!std::isfinite(LoadKg))
		{
			LoadKg = 8.0;
		}
		LoadKg = ClampFinite(LoadKg, 0.0, 60.0);

		const bool bSitting = Work.bSitting;

		const double P = Effort * (1.0 + LoadKg / 40.0);

		const double OldHunger = ClampFinite(Hunger, 0.0, 1.0);
		const double OldThirst = ClampFinite(Thirst, 0.0, 1.0);
		const double OldAwake = ClampFinite(AwakeHours, 0.0, 72.0);
		const double OldSleepiness = ClampFinite((OldAwake - 14.0) / 10.0, 0.0, 1.0);
		const bool bWasSpent = bSpent;

		AwakeHours += StepSeconds / 3600.0;
		Hunger += (0.1 + 0.2 * Effort) * StepSeconds / 3600.0;
		Thirst += (1.0 / 6.0 + Effort / 3.0) * StepSeconds / 3600.0;

		AwakeHours = ClampFinite(AwakeHours, 0.0, 72.0);
		Hunger = ClampFinite(Hunger, 0.0, 1.0);
		Thirst = ClampFinite(Thirst, 0.0, 1.0);

		const double Most = GetMost();

		if (P > 0.3)
		{
			Breath -= (P - 0.3) / 90.0 * StepSeconds;
			if (Breath < 0.0)
			{
				Breath = 0.0;
			}
		}
		else
		{
			if (Breath > Most)
			{
				Breath -= (1.0 / 60.0) * StepSeconds;
				if (Breath < Most)
				{
					Breath = Most;
				}
			}
			else
			{
				double Rate = (0.3 - P) / 0.3 / 45.0;
				if (bSitting)
				{
					Rate *= 2.0;
				}
				Breath += Rate * StepSeconds;
				if (Breath > Most)
				{
					Breath = Most;
				}
				if (Breath < 0.0)
				{
					Breath = 0.0;
				}
			}
		}

		// Spent only at the very bottom, and from then on until he has a good part of it back.
		const double Enough = (Most < 0.3) ? Most : 0.3;
		bSpent = Breath <= 0.0 || (bSpent && Breath < Enough - StepTolerance);

		if (bSpent && !bWasSpent)
		{
			SetPending(static_cast<int>(TiredNews::Spent));
		}
		if (!bSpent)
		{
			bPending[static_cast<int>(TiredNews::Spent)] = false;
		}

		const double NewHunger = ClampFinite(Hunger, 0.0, 1.0);
		const double NewThirst = ClampFinite(Thirst, 0.0, 1.0);
		const double NewAwake = ClampFinite(AwakeHours, 0.0, 72.0);
		const double NewSleepiness = ClampFinite((NewAwake - 14.0) / 10.0, 0.0, 1.0);

		if (OldThirst < 0.5 && NewThirst >= 0.5)
		{
			SetPending(static_cast<int>(TiredNews::Thirsty));
		}
		if (OldThirst < 0.8 && NewThirst >= 0.8)
		{
			SetPending(static_cast<int>(TiredNews::Thirsty));
		}
		if (OldHunger < 0.5 && NewHunger >= 0.5)
		{
			SetPending(static_cast<int>(TiredNews::Hungry));
		}
		if (OldHunger < 0.8 && NewHunger >= 0.8)
		{
			SetPending(static_cast<int>(TiredNews::Hungry));
		}
		if (OldSleepiness < 0.3 && NewSleepiness >= 0.3)
		{
			SetPending(static_cast<int>(TiredNews::Sleepy));
		}
		if (OldSleepiness < 0.7 && NewSleepiness >= 0.7)
		{
			SetPending(static_cast<int>(TiredNews::Sleepy));
		}

		const double Aim = GetBreathingAim();
		const double MaxChange = 0.15 * StepSeconds;
		if (Breathing < Aim)
		{
			Breathing += MaxChange;
			if (Breathing > Aim)
			{
				Breathing = Aim;
			}
		}
		else if (Breathing > Aim)
		{
			Breathing -= MaxChange;
			if (Breathing < Aim)
			{
				Breathing = Aim;
			}
		}
		Breathing = ClampFinite(Breathing, 0.0, 1.0);
	}

	void Tired::Tick(double Dt, const TiredWork& Work)
	{
		if (!std::isfinite(Dt) || Dt <= 0.0)
		{
			return;
		}
		if (Dt > 3600.0)
		{
			Dt = 3600.0;
		}
		Rest += Dt;
		while (Rest >= StepSeconds - StepTolerance)
		{
			Rest -= StepSeconds;
			DoStep(Work);
		}
	}

	void Tired::Pass(double Hours, bool bAsleep)
	{
		if (!std::isfinite(Hours) || Hours <= 0.0)
		{
			return;
		}
		if (Hours > 48.0)
		{
			Hours = 48.0;
		}

		AdvanceTime(Hours * 3600.0);

		const double OldHunger = ClampFinite(Hunger, 0.0, 1.0);
		const double OldThirst = ClampFinite(Thirst, 0.0, 1.0);
		const double OldAwake = ClampFinite(AwakeHours, 0.0, 72.0);
		const double OldSleepiness = ClampFinite((OldAwake - 14.0) / 10.0, 0.0, 1.0);

		const double HungerRate = bAsleep ? 0.05 : 0.1;
		const double ThirstRate = bAsleep ? (1.0 / 12.0) : (1.0 / 6.0);

		Hunger += HungerRate * Hours;
		Thirst += ThirstRate * Hours;

		if (bAsleep)
		{
			AwakeHours -= 2.0 * Hours;
		}
		else
		{
			AwakeHours += Hours;
		}

		Hunger = ClampFinite(Hunger, 0.0, 1.0);
		Thirst = ClampFinite(Thirst, 0.0, 1.0);
		AwakeHours = ClampFinite(AwakeHours, 0.0, 72.0);

		Breath = GetMost();
		bSpent = false;
		bPending[static_cast<int>(TiredNews::Spent)] = false;
		Breathing = GetBreathingAim();

		const double NewHunger = ClampFinite(Hunger, 0.0, 1.0);
		const double NewThirst = ClampFinite(Thirst, 0.0, 1.0);
		const double NewAwake = ClampFinite(AwakeHours, 0.0, 72.0);
		const double NewSleepiness = ClampFinite((NewAwake - 14.0) / 10.0, 0.0, 1.0);

		if (OldThirst < 0.5 && NewThirst >= 0.5)
		{
			SetPending(static_cast<int>(TiredNews::Thirsty));
		}
		if (OldThirst < 0.8 && NewThirst >= 0.8)
		{
			SetPending(static_cast<int>(TiredNews::Thirsty));
		}
		if (OldHunger < 0.5 && NewHunger >= 0.5)
		{
			SetPending(static_cast<int>(TiredNews::Hungry));
		}
		if (OldHunger < 0.8 && NewHunger >= 0.8)
		{
			SetPending(static_cast<int>(TiredNews::Hungry));
		}
		if (OldSleepiness < 0.3 && NewSleepiness >= 0.3)
		{
			SetPending(static_cast<int>(TiredNews::Sleepy));
		}
		if (OldSleepiness < 0.7 && NewSleepiness >= 0.7)
		{
			SetPending(static_cast<int>(TiredNews::Sleepy));
		}
	}

	void Tired::Eat(double Share)
	{
		if (!std::isfinite(Share) || Share <= 0.0)
		{
			return;
		}
		if (Share > 1.0)
		{
			Share = 1.0;
		}
		Hunger -= 0.7 * Share;
		if (Hunger < 0.0)
		{
			Hunger = 0.0;
		}
	}

	void Tired::Drink(double Share)
	{
		if (!std::isfinite(Share) || Share <= 0.0)
		{
			return;
		}
		if (Share > 1.0)
		{
			Share = 1.0;
		}
		Thirst -= 0.8 * Share;
		if (Thirst < 0.0)
		{
			Thirst = 0.0;
		}
	}

	double Tired::GetBreath() const
	{
		return ClampFinite(Breath, 0.0, 1.0);
	}

	double Tired::GetMost() const
	{
		const double Sleepiness = ClampFinite((ClampFinite(AwakeHours, 0.0, 72.0) - 14.0) / 10.0, 0.0, 1.0);
		const double H = ClampFinite(Hunger, 0.0, 1.0);
		const double T = ClampFinite(Thirst, 0.0, 1.0);
		return ClampFinite(1.0 - 0.35 * Sleepiness - 0.25 * H - 0.4 * T, 0.25, 1.0);
	}

	bool Tired::IsSpent() const
	{
		return bSpent;
	}

	double Tired::GetHunger() const
	{
		return ClampFinite(Hunger, 0.0, 1.0);
	}

	double Tired::GetThirst() const
	{
		return ClampFinite(Thirst, 0.0, 1.0);
	}

	double Tired::GetSleepiness() const
	{
		const double A = ClampFinite(AwakeHours, 0.0, 72.0);
		return ClampFinite((A - 14.0) / 10.0, 0.0, 1.0);
	}

	double Tired::GetAwakeHours() const
	{
		return ClampFinite(AwakeHours, 0.0, 72.0);
	}

	double Tired::GetBreathing() const
	{
		return ClampFinite(Breathing, 0.0, 1.0);
	}

	double Tired::GetClimbSpeed() const
	{
		const double BreathValue = ClampFinite(Breath, 0.0, 1.0);
		const double Sleepiness = GetSleepiness();
		const double Ratio = ClampFinite(BreathValue / 0.4, 0.0, 1.0);
		return (0.45 + 0.55 * Ratio) * (1.0 - 0.15 * Sleepiness);
	}

	double Tired::GetHandTime() const
	{
		const double Sleepiness = GetSleepiness();
		const double T = ClampFinite(Thirst, 0.0, 1.0);
		return 1.0 + 0.4 * Sleepiness + 0.2 * ClampFinite((T - 0.5) / 0.5, 0.0, 1.0);
	}

	double Tired::GetBlur() const
	{
		const double Sleepiness = GetSleepiness();
		const double T = ClampFinite(Thirst, 0.0, 1.0);
		const double A = ClampFinite((Sleepiness - 0.5) / 0.5, 0.0, 1.0);
		const double B = ClampFinite((T - 0.7) / 0.3, 0.0, 1.0);
		return (std::max)(A, B);
	}

	bool Tired::TakeNews(TiredNews& Out)
	{
		for (int I = 0; I < NumNews; ++I)
		{
			if (bPending[I])
			{
				const TiredNews Kind = static_cast<TiredNews>(static_cast<uint8_t>(I));
				bool bValid = true;

				if (Kind == TiredNews::Spent && !IsSpent())
				{
					bValid = false;
				}

				if (bValid && Cooldown[I] > 0.0)
				{
					bValid = false;
				}

				if (bValid)
				{
					bPending[I] = false;
					Cooldown[I] = (Kind == TiredNews::Spent) ? 60.0 : 300.0;
					Out = Kind;
					return true;
				}

				bPending[I] = false;
			}
		}
		return false;
	}

	TiredSave Tired::Save() const
	{
		TiredSave Saved;
		Saved.Breath = ClampFinite(Breath, 0.0, 1.0);
		Saved.AwakeHours = ClampFinite(AwakeHours, 0.0, 72.0);
		Saved.Hunger = ClampFinite(Hunger, 0.0, 1.0);
		Saved.Thirst = ClampFinite(Thirst, 0.0, 1.0);
		return Saved;
	}

	void Tired::Load(const TiredSave& From)
	{
		double InBreath = From.Breath;
		if (!std::isfinite(InBreath))
		{
			InBreath = 1.0;
		}
		double InAwake = From.AwakeHours;
		if (!std::isfinite(InAwake))
		{
			InAwake = 0.0;
		}
		double InHunger = From.Hunger;
		if (!std::isfinite(InHunger))
		{
			InHunger = 0.0;
		}
		double InThirst = From.Thirst;
		if (!std::isfinite(InThirst))
		{
			InThirst = 0.0;
		}

		Breath = ClampFinite(InBreath, 0.0, 1.0);
		AwakeHours = ClampFinite(InAwake, 0.0, 72.0);
		Hunger = ClampFinite(InHunger, 0.0, 1.0);
		Thirst = ClampFinite(InThirst, 0.0, 1.0);
		bSpent = (Breath == 0.0);
		Breathing = GetBreathingAim();
		Rest = 0.0;

		for (int I = 0; I < NumNews; ++I)
		{
			bPending[I] = false;
			Cooldown[I] = 0.0;
		}
	}

	void Tired::Reset()
	{
		Breath = 1.0;
		AwakeHours = 0.0;
		Hunger = 0.0;
		Thirst = 0.0;
		bSpent = false;
		Breathing = 0.0;
		Rest = 0.0;

		for (int I = 0; I < NumNews; ++I)
		{
			bPending[I] = false;
			Cooldown[I] = 0.0;
		}
	}
} // namespace TD::Body
