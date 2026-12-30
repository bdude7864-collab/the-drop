// THE DROP - looter tests: what he sees and hears, coming to look, the threat, the warning shot, running.
#include "../Source/TheDrop/Creature/TDLooterBrain.h"

#include <cmath>
#include <cstdio>

using namespace TD::Creature;

namespace
{
int Passed = 0;
int Failed = 0;

void Report(const char* Name, bool bOk, const char* Detail)
{
	std::printf("[%s] %s  %s\n", bOk ? "PASS" : "FAIL", Name, Detail);
	(bOk ? Passed : Failed)++;
}

struct World
{
	LooterBrain Brain;
	Vec Pos;                 // the looter
	Vec Player{20.0, 0.0, 0.0};
	double Lamp = 0.0;       // the player's lamp, lumens (0 = off)
	bool bInSight = true;
	bool bArmed = false;
	LooterLight Thrown;      // a thrown light, if Lumens > 0
	LooterNoise Noise;       // one noise, if Reach > 0 (cleared after a step)
	bool bWall = false;      // something in his way: he can't get past X = 4
	bool bGlim = false;      // a Glim he can see
	Vec Glim;
	int Threats = 0, Shots = 0, Scared = 0, Fled = 0, Noticed = 0, GaveUp = 0;
	LooterMove Last;

	World() { Brain.Reset(Pos); }

	void Step(double Dt = 0.05)
	{
		LooterLight Lights[2];
		int N = 0;
		if (Lamp > 0.0)
		{
			Lights[N].Pos = Player;
			Lights[N].Lumens = Lamp;
			Lights[N].bPlayer = true;
			Lights[N].bInSight = bInSight;
			++N;
		}
		if (Thrown.Lumens > 0.0)
		{
			Lights[N++] = Thrown;
		}
		LooterSense In;
		In.Pos = Pos;
		In.Player = Player;
		In.bPlayerInSight = bInSight;
		In.bPlayerArmed = bArmed;
		In.bGlimInSight = bGlim;
		In.Glim = Glim;
		In.Lights = Lights;
		In.NumLights = N;
		In.Noises = &Noise;
		In.NumNoises = Noise.Reach > 0.0 ? 1 : 0;
		Last = Brain.Tick(Dt, In);
		Noise.Reach = 0.0;
		switch (Last.Event)
		{
		case LooterEvent::Threat: ++Threats; break;
		case LooterEvent::WarningShot: ++Shots; break;
		case LooterEvent::ScaredShot: ++Scared; break;
		case LooterEvent::Fled: ++Fled; break;
		case LooterEvent::Noticed: ++Noticed; break;
		case LooterEvent::GaveUp: ++GaveUp; break;
		default: break;
		}
		const double D = Distance(Pos, Last.Goal);   // walk straight at the goal
		if (Last.Speed > 0.0 && D > 1e-6)
		{
			const double Go = std::fmin(D, Last.Speed * Dt);
			Pos.X += (Last.Goal.X - Pos.X) / D * Go;
			Pos.Y += (Last.Goal.Y - Pos.Y) / D * Go;
			if (bWall && Pos.X > 4.0)
			{
				Pos.X = 4.0;
			}
		}
	}

	void Run(double Seconds)
	{
		for (double T = 0.0; T < Seconds; T += 0.05)
		{
			Step();
		}
	}
};

void TestLamps()
{
	char Buf[200];
	World Red12, Red25, White40, Hidden;
	Red12.Player = {12.0, 0.0, 0.0};  Red12.Lamp = 60.0;   Red12.Run(1.0);
	Red25.Player = {25.0, 0.0, 0.0};  Red25.Lamp = 60.0;   Red25.Run(1.0);
	White40.Player = {40.0, 0.0, 0.0}; White40.Lamp = 450.0; White40.Run(1.0);
	Hidden.Player = {12.0, 0.0, 0.0}; Hidden.Lamp = 450.0; Hidden.bInSight = false; Hidden.Run(1.0);
	const bool bOk = Red12.Brain.GetState() != LooterState::Work && Red25.Brain.GetState() == LooterState::Work
		&& White40.Brain.GetState() != LooterState::Work && Hidden.Brain.GetState() == LooterState::Work;
	std::snprintf(Buf, sizeof(Buf), "red 60 lm seen from %.1f m (at 12: %s, at 25: %s), white at 40: %s, behind a wall: %s",
		Red12.Brain.SeesLampFrom(60.0), LooterStateName(Red12.Brain.GetState()), LooterStateName(Red25.Brain.GetState()),
		LooterStateName(White40.Brain.GetState()), LooterStateName(Hidden.Brain.GetState()));
	Report("l1 he sees any lamp, red included, only less far", bOk, Buf);
}

void TestNoise()
{
	char Buf[200];
	World Far, Near;
	Far.Noise = {{10.0, 0.0, 0.0}, 6.0};
	Far.Step();
	const bool bDeaf = Far.Brain.GetState() == LooterState::Work;
	Near.Player = {40.0, 30.0, 0.0};
	Near.Noise = {{10.0, 0.0, 0.0}, 14.0};
	Near.Step();
	const bool bAlert = Near.Brain.GetState() == LooterState::Alert && Near.Last.Speed == 0.0;
	Near.Run(4.0);
	const bool bWalking = Near.Brain.GetState() == LooterState::Search && Near.Pos.X > 1.0;
	Near.Run(12.0);
	const bool bLooked = Near.GaveUp == 1;
	Near.Run(12.0);
	const bool bBack = Near.Brain.GetState() == LooterState::Work && Distance(Near.Pos, Vec{}) <= 1.0;
	std::snprintf(Buf, sizeof(Buf), "a walk 10 m off unheard %d; a run heard: stops %d, walks over %d, gives up %d, back at work %d",
		bDeaf, bAlert, bWalking, bLooked, bBack);
	Report("l2 he hears, comes to look, and goes back to work", bDeaf && bAlert && bWalking && bLooked && bBack, Buf);
}

void TestShadow()
{
	char Buf[200];
	World Dark, Close;
	Dark.Player = {10.0, 0.0, 0.0};
	Dark.Run(3.0);
	Close.Player = {5.0, 0.0, 0.0};
	Close.Run(1.0);
	const bool bOk = Dark.Brain.GetState() == LooterState::Work && Close.Brain.GetState() == LooterState::Confront;
	std::snprintf(Buf, sizeof(Buf), "no lamp, silent: at 10 m %s, at 5 m (inside his work light) %s",
		LooterStateName(Dark.Brain.GetState()), LooterStateName(Close.Brain.GetState()));
	Report("l3 in the dark and quiet he doesn't see you until his own light does", bOk, Buf);
}

void TestThreat()
{
	char Buf[200];
	World W;
	W.Player = {10.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(8.0);
	const bool bOk = W.Brain.GetState() == LooterState::Confront && W.Threats == 1 && W.Shots == 0 && Distance(W.Pos, Vec{}) < 0.01;
	std::snprintf(Buf, sizeof(Buf), "seen at 10 m for 8 s: %s, %d threat(s), %d shot(s), he moved %.2f m",
		LooterStateName(W.Brain.GetState()), W.Threats, W.Shots, Distance(W.Pos, Vec{}));
	Report("l4 face to face he stands his ground and says it once", bOk, Buf);
}

void TestWarningAndFlight()
{
	char Buf[240];
	World W;
	W.Player = {10.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(2.0);
	W.Player = {5.0, 0.0, 0.0};
	W.Run(4.0);
	const int ShotsAt5 = W.Shots;
	const bool bHeld = W.Brain.GetState() == LooterState::Confront;
	W.Player = {2.5, 0.0, 0.0};
	W.Run(3.0);
	const bool bRan = W.Fled == 1 && W.Brain.GetState() == LooterState::Flee && W.Pos.X < -8.0;
	const bool bOk = ShotsAt5 == 1 && bHeld && bRan && W.Shots == 1 && W.Threats == 1;
	std::snprintf(Buf, sizeof(Buf), "at 5 m: %d warning shot, still %s; at 2.5 m: fled %d, %.1f m away after 3 s; %d shot(s), %d threat(s) in all",
		ShotsAt5, bHeld ? "there" : "gone", W.Fled, -W.Pos.X, W.Shots, W.Threats);
	Report("l5 one warning shot, and cornered he runs", bOk, Buf);
}

void TestPistol()
{
	char Buf[200];
	World W;
	W.Player = {10.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(2.0);
	W.bArmed = true;
	W.Run(2.0);
	const bool bOk = W.Brain.GetState() == LooterState::Flee && W.Shots == 0 && W.Fled == 1;
	std::snprintf(Buf, sizeof(Buf), "pistol out at 10 m: %s, %d warning shot(s)", LooterStateName(W.Brain.GetState()), W.Shots);
	Report("l6 show him the pistol and he runs", bOk, Buf);
}

void TestLost()
{
	char Buf[200];
	World W;
	W.Player = {10.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(2.0);
	W.Lamp = 0.0;                       // lamp off, and away round a corner
	W.Player = {10.0, 40.0, 0.0};
	W.bInSight = false;
	W.Run(3.0);
	const bool bWaits = W.Brain.GetState() == LooterState::Confront;
	W.Run(8.0);
	const bool bLooks = W.Brain.GetState() == LooterState::Search && W.Pos.X > 5.0;
	W.Run(20.0);
	const bool bBack = W.Brain.GetState() == LooterState::Work;
	W.Player = {10.0, 0.0, 0.0};        // and the next meeting starts over
	W.Lamp = 60.0;
	W.bInSight = true;
	W.Run(2.0);
	const bool bOk = bWaits && bLooks && bBack && W.Threats == 2;
	std::snprintf(Buf, sizeof(Buf), "light out: waits %d, comes to look where you were %d, back at work %d; met again: %d threats in all",
		bWaits, bLooks, bBack, W.Threats);
	Report("l7 go dark and he comes to look, finds nothing, goes back", bOk, Buf);
}

void TestDecoy()
{
	char Buf[200];
	World W;
	W.Player = {40.0, 30.0, 0.0};
	W.Thrown.Pos = {9.0, 0.0, 0.0};
	W.Thrown.Lumens = 60.0;             // a red flare: a Glim wouldn't see it, he does
	W.Run(3.0);
	const bool bDrawn = W.Brain.GetState() == LooterState::Search;
	W.Run(40.0);                        // it burns on; he has looked once
	const bool bOk = bDrawn && W.GaveUp == 1 && W.Noticed == 1 && W.Brain.GetState() == LooterState::Work;
	std::snprintf(Buf, sizeof(Buf), "a red flare 9 m off: drawn %d, gave up %d time(s), noticed %d time(s), then %s",
		bDrawn, W.GaveUp, W.Noticed, LooterStateName(W.Brain.GetState()));
	Report("l8 a thrown light draws him once, not for ever", bOk, Buf);
}
void TestHint()
{
	char Buf[200];
	World W;
	W.Player = {5.0, 0.0, 0.0};        // you walk right in on him
	W.Lamp = 60.0;
	W.Run(2.0);
	const int Early = W.Shots;
	W.Run(1.5);
	const bool bOk = W.Threats == 1 && Early == 0 && W.Shots == 1;
	std::snprintf(Buf, sizeof(Buf), "met at 5 m: %d threat, %d shot(s) in the first 2 s, %d by 3.5 s", W.Threats, Early, W.Shots);
	Report("l10 he gives you a moment between the words and the shot", bOk, Buf);
}

void TestIgnored()
{
	char Buf[260];
	World W, Back;
	W.Player = {5.0, 0.0, 0.0};        // you stand there and ignore him
	W.Lamp = 60.0;
	W.Run(12.0);
	const int Warned = W.Shots, ScaredBy12 = W.Scared;
	const bool bStill = W.Brain.GetState() == LooterState::Confront && Distance(W.Pos, Vec{}) < 0.01;
	W.Run(18.0);                       // and go on ignoring him: six rounds, then he's off
	const bool bEmptied = W.Shots + W.Scared == 6 && W.Fled == 1 && W.Brain.GetState() == LooterState::Flee;
	Back.Player = {5.0, 0.0, 0.0};
	Back.Lamp = 60.0;
	Back.Run(8.0);
	Back.Player = {9.0, 0.0, 0.0};     // you back off after the second shot: he stops
	Back.Run(12.0);
	const bool bStops = Back.Shots == 1 && Back.Scared == 1 && Back.Fled == 0 && Back.Brain.GetState() == LooterState::Confront;
	const bool bOk = Warned == 1 && ScaredBy12 == 2 && bStill && bEmptied && bStops && W.Threats == 1;
	std::snprintf(Buf, sizeof(Buf), "12 s at 5 m: %d warning + %d frightened shot(s), he %s; 30 s: %d shots in all, then fled %d; backing off stops it %d",
		Warned, ScaredBy12, bStill ? "holds his ground" : "moved", W.Shots + W.Scared, W.Fled, bStops);
	Report("l12 ignore the warning and he fires into the air again, frightened, till you back off or it's empty", bOk, Buf);
}

// Found by review, Dec 14: seeing you at any distance kept him in the confrontation for ever, and going back to work
// refilled his gun.
void TestBackedOffAndEmpty()
{
	char Buf[260];
	World Far;
	Far.Player = {5.0, 0.0, 0.0};
	Far.Lamp = 60.0;
	Far.Run(8.0);
	const bool bConfronting = Far.Brain.GetState() == LooterState::Confront;
	Far.Player = {20.0, 0.0, 0.0};     // right off, lamp still on: he can see you the whole time
	Far.Run(12.0);
	const bool bLetGo = Far.Brain.GetState() != LooterState::Confront && Far.Fled == 0;
	World W;
	W.Player = {5.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(30.0);                        // six rounds, then he's off
	const int First = W.Shots + W.Scared;
	W.Player = {200.0, 0.0, 0.0};      // you leave; he comes back to his work
	W.Lamp = 0.0;
	W.Run(120.0);
	const bool bBack = W.Brain.GetState() == LooterState::Work;
	W.Player = {W.Pos.X + 5.0, W.Pos.Y, 0.0};
	W.Lamp = 60.0;
	const int FledBefore = W.Fled;
	W.Run(30.0);                        // the second meeting: the gun is still empty
	const int Second = W.Shots + W.Scared - First;
	const bool bOk = bConfronting && bLetGo && First == 6 && bBack && Second == 0 && W.Fled == FledBefore + 1;
	std::snprintf(Buf, sizeof(Buf), "at 20 m with the lamp on he %s; %d shots at the first meeting, back at work %d, %d at the second, fled again %d",
		bLetGo ? "lets it go" : "still confronts", First, bBack, Second, W.Fled - FledBefore);
	Report("l12b back right off and he lets it go; an emptied gun stays empty at the next meeting", bOk, Buf);
}

void TestTalk()
{
	char Buf[260];
	World W;
	W.Player = {5.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(1.0);                         // he's said his piece; you start talking
	W.Brain.SetParley(true);
	W.Run(20.0);
	const bool bHeardOut = W.Shots + W.Scared == 0 && W.Brain.GetState() == LooterState::Confront;
	W.Player = {2.5, 0.0, 0.0};         // even right up to him
	W.Run(3.0);
	const bool bNotCornered = W.Fled == 0;
	W.Player = {5.0, 0.0, 0.0};
	W.Brain.SetParley(false);           // nothing agreed
	W.Run(2.0);
	const int Soon = W.Shots;
	W.Run(1.0);
	const bool bAgain = Soon == 0 && W.Shots == 1;
	std::snprintf(Buf, sizeof(Buf), "20 s talking at 5 m: %d shot(s); at 2.5 m he %s; talk over: %d shot in 2 s, %d by 3 s",
		bHeardOut ? 0 : W.Shots + W.Scared, bNotCornered ? "stays" : "ran", Soon, W.Shots);
	Report("l13 while you're talking he holds his fire and his ground, and after it you get the moment again",
		bHeardOut && bNotCornered && bAgain, Buf);
}

void TestTruce()
{
	char Buf[260];
	World W;
	W.Player = {8.0, 0.0, 0.0};
	W.Lamp = 60.0;
	W.Run(1.0);
	W.Brain.Truce();                    // you talked your way past
	W.Player = {4.0, 0.0, 0.0};         // and walk by him, lamp on, on noisy feet
	W.Noise = {{4.0, 0.0, 0.0}, 14.0, true};
	W.Run(10.0);
	const bool bLetBe = W.Brain.GetState() == LooterState::Work && W.Threats == 1 && W.Shots == 0;
	W.bArmed = true;                    // then you show him the pistol
	W.Run(1.0);
	const bool bOver = W.Brain.GetState() == LooterState::Flee && !W.Brain.IsCalm();
	World Later;
	Later.Player = {8.0, 0.0, 0.0};
	Later.Lamp = 60.0;
	Later.Run(1.0);
	Later.Brain.Truce();
	Later.Player = {60.0, 40.0, 0.0};
	Later.Run(301.0);                   // five minutes on it's a new meeting
	Later.Player = {8.0, 0.0, 0.0};
	Later.Run(2.0);
	const bool bWearsOff = Later.Threats == 2 && Later.Brain.GetState() == LooterState::Confront;
	std::snprintf(Buf, sizeof(Buf), "truce: 10 s walking past at 4 m he's %s; pistol out: %s; five minutes later he says it again %d",
		bLetBe ? "at work" : "not having it", bOver ? "he runs" : "nothing", bWearsOff);
	Report("l14 talked past, he leaves you and your lamp be; the pistol ends it; it wears off", bLetBe && bOver && bWearsOff, Buf);
}

void TestBlocked()
{
	char Buf[200];
	World W;
	W.bWall = true;
	W.Player = {40.0, 30.0, 0.0};
	W.Noise = {{12.0, 0.0, 0.0}, 14.0};   // a noise beyond something he can't get past
	W.Step();
	W.Run(8.0);
	const bool bTried = W.Brain.GetState() == LooterState::Search && W.Pos.X > 3.9;
	W.Run(8.0);
	const bool bGaveUp = W.GaveUp == 1;
	W.Run(10.0);
	const bool bOk = bTried && bGaveUp && W.Brain.GetState() == LooterState::Work;
	std::snprintf(Buf, sizeof(Buf), "walks to the wall %d, looks from there and gives up %d, then %s", bTried, bGaveUp,
		LooterStateName(W.Brain.GetState()));
	Report("l11 blocked on the way, he looks from where he got to and goes back", bOk, Buf);
}

void TestGlim()
{
	char Buf[200];
	World Far, Near;
	Far.Player = {60.0, 40.0, 0.0};
	Far.bGlim = true;
	Far.Glim = {0.0, 14.0, 0.0};
	Far.Run(2.0);
	Near.Player = {10.0, 0.0, 0.0};     // even in the middle of telling you to clear off
	Near.Lamp = 60.0;
	Near.Run(2.0);
	Near.bGlim = true;
	Near.Glim = {0.0, 8.0, 0.0};
	Near.Run(3.0);
	const bool bRan = Far.Brain.GetState() == LooterState::Work && Near.Brain.GetState() == LooterState::Flee && Near.Fled == 1
		&& Near.Shots == 0 && Near.Pos.Y < -8.0;
	const double RanTo = -Near.Pos.Y;
	Near.bGlim = false;                 // it's gone: he doesn't walk straight back
	Near.Lamp = 0.0;
	Near.Player = {60.0, 40.0, 0.0};
	Near.Run(15.0);
	const bool bStoodOff = Near.Brain.GetState() == LooterState::Return && Near.Last.Speed == 0.0 && -Near.Pos.Y > 20.0;
	Near.Run(60.0);
	const bool bBack = Near.Brain.GetState() == LooterState::Work;
	std::snprintf(Buf, sizeof(Buf), "a Glim at 14 m: %s; at 8 m he runs (%.1f m in 3 s, %d warning shots); it goes: stands off %d, back at work later %d",
		LooterStateName(Far.Brain.GetState()), RanTo, Near.Shots, bStoodOff, bBack);
	Report("l9 a Glim close by and he runs from it, and keeps away a while", bRan && bStoodOff && bBack, Buf);
}
} // namespace

int main()
{
	TestLamps();
	TestNoise();
	TestShadow();
	TestThreat();
	TestWarningAndFlight();
	TestPistol();
	TestLost();
	TestDecoy();
	TestHint();
	TestIgnored();
	TestBackedOffAndEmpty();
	TestTalk();
	TestTruce();
	TestBlocked();
	TestGlim();
	std::printf("%d passed, %d failed\n", Passed, Failed);
	return Failed == 0 ? 0 : 1;
}
