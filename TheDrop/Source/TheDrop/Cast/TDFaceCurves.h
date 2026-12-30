// THE DROP - puts together what a MetaHuman's face does: where it looks (TDGaze), what it says (TDSpeech) and what it feels
// (TDMood), as the control curves of its rig. Plain C++17, no Unreal headers (tested offline: unreal/RopeTests/test_mood.cpp).
//
// The words and the feeling often want the same curve, the corners of the mouth above all. They are added up and kept within 0
// to 1. A blink goes before everything the lids do besides.
#pragma once

#include "TDGaze.h"
#include "TDMood.h"
#include "TDSpeech.h"

namespace TD::Cast
{
constexpr int MaxFaceCurves = 96;

int NumFaceCurves();
// The name of a control as the rig knows it, without the "CTRL_expressions_" in front of it.
const char* FaceCurveName(int Index);
// Writes NumFaceCurves() values, 0 to 1.
void MixFace(const GazePose& Look, const MouthPose& Mouth, const FacePose& Feels, float (&Out)[MaxFaceCurves]);
} // namespace TD::Cast
