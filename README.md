# THE DROP

A first-person rope and survival game about going down into a sinkhole. It is set in a British town, at night, in the rain. Ropes, knots and lamps behave as they do in real life, there is no gore, and nobody is a hero.

![Under the bridge](docs/screenshot_1.jpg)

This is an **early build with the first mission**, 1.1 *Graybridge*, and the short film after it. The whole game is planned as five acts and is still being made.

| | | |
|---|---|---|
| ![Eli](docs/screenshot_2.jpg) | ![Low Bank, just before](docs/screenshot_3.jpg) | ![Low Bank, 2:14 a.m.](docs/screenshot_4.jpg) |

## Play it (Windows)

1. Download `THE_DROP_v0.2.0_Windows.zip` from the [latest release](../../releases/latest) (1.8 GB).
2. Right-click the zip, choose **Extract All**.
3. Open the folder and start `TheDrop.exe`. Nothing has to be installed.

Windows does not know the program yet and may stop it: choose **More info**, then **Run anyway**. The first start takes longest, because the game tries out your graphics card once and picks the picture quality.

**You need** Windows 10 or 11 (64 bit), a graphics card with DirectX 12 and about 5 GB of free disk space. The game was made on a laptop with an RTX 4070; on much older cards set the quality to Low in the settings.

**Please know:** it is dark, there are sudden loud moments and flashing emergency lights. If flashing lights are a problem for you, please do not play it. Nobody speaks yet: what people say is written on the screen.

Your saved game and a small log of the session (where you were, how fast you went down) lie in `%LOCALAPPDATA%\TheDrop`. They stay on your computer; delete the folder to remove them.

## Controls

| | Keyboard and mouse | Controller |
|---|---|---|
| Walk, look | WASD, mouse | sticks |
| Use, take, hold on | E | X |
| Clip in to the rope | R | hold X |
| Down the rope | hold E | LT |
| Change over to climb, then climb | press F for each step, then hold F | RT |
| Out over an edge | B, for each step | RB |
| Off the rope | X | hold X |
| Lamp: white, red, off | L | D-pad up |
| Menu and all controls | Esc | Start |

What you look at tells you which key it wants. If you are stuck for a while, a line tells you what to do next. What is new in each version stands in [CHANGES.md](CHANGES.md).

## What is in this repository

The code of the whole game, not only of this build.

- `TheDrop/Source`: the game in C++ for Unreal Engine 5.8. `Rope/` is the rope solver with its friction, wear and knots, `Mission/` holds the missions, `Body/` cold, tiredness and injuries, `Gear/` the head lamp, `UI/` everything on the screen.
- `unreal/RopeTests`: tests of the rules. They need no engine, only a C++17 compiler: `unreal/RopeTests/build_and_run.sh`, or `tools/td_rules.py` with Visual Studio.
- `unreal/Python`: scripts that build the levels in the editor.
- `blender`: scripts that make the models and textures.
- `tools`: sounds made from nothing, test runs, measuring.

Models, textures, sounds and maps are not in here, because they are too large and not open. The code can be read, built and tested without them, but the game itself needs them: to play, take the release.

## How it is made

I decide what the game is, what happens in it and how it should look and feel, and I play and judge it. A large part of the code, the Blender scripts and the texts was written with AI (Claude, and a few files by Qwen; those say so in their first line).

## Licence and credits

The code is under the licence in [LICENSE](LICENSE). The game's story, name, pictures, models, sounds and the released build are not: all rights reserved. The parked cars are by Comrade1280 and Daniel Zhabotinsky (CC BY 4.0), see [CREDITS.md](CREDITS.md). Made with Unreal Engine and Blender. Unreal is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere.