// THE DROP - how Eli handles the pistol (plain C++, no engine types; tests: unreal/RopeTests/test_pistol.cpp).
//
// Drawing it, putting it away and reloading it, as pictures over time: where the gun is, where the left hand is and what
// it does, where the magazine is. The timing and the places follow film of real reloads: the gun comes in towards the
// chin with its muzzle up, the empty magazine falls while the left hand is already on its way to the belt, the fresh one
// comes up with the index finger along its front, goes in, and is struck home with the heel of the hand; on its way back
// to the grip the left thumb lets the slide go. Eli is no marksman and wears gloves, so he takes three seconds, not one.
//
// Lengths in cm, angles in degrees, time in seconds. Camera space: +X ahead, +Y right, +Z up; turns as Unreal's
// rotators (pitch: muzzle up, yaw: to the right, roll: the top to the right).
#pragma once

namespace TD::Gear
{
// Where the gun is, from where it is held to shoot: moved in camera space, turned about the middle of its grip.
struct GunOffset
{
	double X = 0.0, Y = 0.0, Z = 0.0;
	double Pitch = 0.0, Yaw = 0.0, Roll = 0.0;
};

// The ways a left hand lies (Body/TDPistolGrips.h has the numbers for each).
enum class LeftHand
{
	Grip,    // round the right hand, thumb forward along the frame
	Belt,    // at the magazine pouch, out of sight (camera space)
	Clip,    // a magazine in it: the foot in the palm, the index finger along the front (goes with the magazine)
	Push,    // open, its heel under the magazine's foot (goes with the magazine)
	Stop     // on its way back to the grip, the thumb on the slide stop
};

enum class MagazineIs
{
	InGun,    // or on its way in or out: DownCm along the well
	Dropped,  // it has left the well by itself: it belongs to the floor now
	InHand,   // the left hand has it (at the belt, or on the way)
	Away      // nowhere to be seen
};

struct PistolPicture
{
	GunOffset Gun;
	LeftHand From = LeftHand::Grip, To = LeftHand::Grip;
	double Way = 0.0;            // 0 at From .. 1 at To, eased
	double ArcOut = 0.0;         // cm the hand swings out to the left on the way ...
	double ArcDown = 0.0;        // ... and down
	double Back = 0.0;           // cm the open hand is drawn back from the magazine's foot before it strikes
	MagazineIs Magazine = MagazineIs::InGun;
	double DownCm = 0.0;         // how far out of the well it is
	bool bFresh = false;         // it is the new one: there are rounds in it
	double Button = 0.0;         // the right thumb on the magazine catch, 0..1
	double Slide = 0.0;          // the left thumb pressing the slide stop, 0..1
};

// When things happen in a reload; what makes a sound is played at these times.
struct ReloadTimes
{
	double Catch = 0.0;      // the button: the magazine comes free
	double Clear = 0.0;      // the old magazine is out of the well
	double Meet = 0.0;       // the fresh one is at the mouth of the well
	double Home = 0.0;       // struck home
	double SlideGo = 0.0;    // the slide runs forward (0: it was never back)
	double End = 0.0;        // both hands on the gun, ready
};

constexpr double WellCm = 9.0;            // how far down the magazine has to go to be out of the gun
constexpr double MeetCm = 10.5;           // where the fresh one waits under the well
constexpr double GripRakeTan = 0.24933;   // the grip leans back 14 degrees: the magazine moves this much back for each cm down

// bSlideBack: the last round is gone and the slide has stayed back. Then the empty magazine is let fall and the slide has
// to be sent forward. With rounds left in it the magazine is taken out by hand and kept.
ReloadTimes TimesOf(bool bSlideBack);
PistolPicture ReloadAt(double Seconds, bool bSlideBack);

// Out of the holster at the right hip and up in front of the eyes; the left hand meets it on the way. Share 0..1.
PistolPicture DrawAt(double Share);

// What a shot does to the gun in the hands, by the time since it (s): up and back, and settled within a third of a second.
GunOffset KickAt(double Seconds);
}
