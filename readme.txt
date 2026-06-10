mario.py - Game Boy Mario Runner
==================================

A Nintendo Game Boy (DMG) style Mario endless runner.
- The entire app window looks like a real original grey Game Boy.
- The screen area shows the actual game in authentic 4-shade greyscale (white / light grey / dark grey / black), exactly like the original Game Boy LCD.
- Buttons are placed in the correct physical locations: D-Pad on the left, A/B on the right, Select/Start in the center below the screen.
- 8-bit synthesized chiptune-style sound effects (no external audio files).

Requirements
------------
Python 3 + pygame

Install with:
    pip install pygame

Run the game:
    python mario.py

(From the Desktop folder or wherever you saved the files)

Controls
--------
Keyboard (recommended):
  Left / Right / A / D     Move left and right (D-Pad)
  Space / Z / Up / W       Jump (A button)
  Enter / S                Start / Restart (after Game Over)

Mouse / Touch:
  Click directly on the drawn Game Boy buttons.
  The D-Pad, A button, and Start button all work when clicked.

Gameplay (now much easier & more fun!)
---------------------------------------
- Classic side-scrolling Mario runner, heavily tuned for accessibility.
- Floaty jumps with generous timing, big Mario hitbox from the start, very forgiving landings and stomps.
- Early game is almost all safe flat ground so you can just run and press jump when you want.
- Difficulty ramps extremely slowly — pipes and enemies appear gradually.
- Run and jump over gaps and pipes. Stomp Goombas from above (very easy to do).
- Collect coins for points.
- The world is endless and procedurally generated (but kind).
- Short hop by tapping, full jump by holding the button.
- Much more screen visible ahead of you (easier to plan jumps).
- Die by side contact or falling — but it's way harder to die by accident now.
- Press Start (or click Start/A) after dying to play again.

The presentation (the full Game Boy device + greyscale LCD game) is exactly the same as before. Only the gameplay parameters and world generation were made friendlier.

Look & Feel
-----------
- The plastic body, screen bezel, power LED, speaker grille, and button shapes are drawn to match the original 1989-1990s grey Game Boy.
- Only the play area inside the screen rectangle uses pure greyscale pixels.
- Everything outside the LCD (the "device") uses the classic Game Boy plastic grey tones.
- Authentic 4-color palette on the game itself (no reds, blues, or greens).

Tips
----
- You can backtrack a little but the camera follows you to the right.
- Pipes and floating platforms appear as you progress.
- Score increases with distance + coins.
- The game feels best with a keyboard, but clicking the physical buttons on the drawn Game Boy is part of the fun.

Files
-----
Desktop/mario.py     - The complete game (single file, self-contained sounds)
Desktop/readme.txt   - This file

Enjoy the Game Boy Mario experience! 
Built to capture the original hardware aesthetic with greyscale LCD gameplay.