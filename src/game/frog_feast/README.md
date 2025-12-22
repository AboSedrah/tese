# Frog Feast 🐸

A Galaga-inspired arcade game where you control a hungry frog catching bugs with its tongue!

## Concept

You are a frog sitting on a lily pad at the bottom of a moonlit pond. Swarms of bugs descend from the night sky in Galaga-style formations. Use your pointing finger to move the frog left and right, and catch bugs with your automatically-firing tongue!

## Controls

- **Point with your index finger** - Move your finger left/right to control the frog's horizontal position
- **Tongue fires automatically** - Every 0.5 seconds, the frog's tongue shoots straight up
- **P / SPACE** - Pause the game
- **ESC** - Return to menu
- **R** - Restart game (when paused or game over)
- **D** - Toggle debug mode (shows hitboxes)
- **/** - Open debug console (when paused)

## Bug Types

| Bug | Health | Points | Behavior |
|-----|--------|--------|----------|
| 🪰 Fly | 1 | 100 | Basic enemy, simple dive patterns |
| 🦟 Mosquito | 1 | 200 | Faster, erratic movement during dives |
| 🪲 Beetle | 2 | 300 | Tanky, takes 2 tongue hits to catch |
| 🐝 Wasp | 1 | 400 | Aggressive, tracks player while diving |
| 🕷️ Spider (Boss) | 5+ | 1000 | Boss enemy, appears every 5 waves |

## Game Mechanics

### Tongue Mechanics
- The tongue extends upward as a pink line
- When it hits a bug, it stops, "eats" the bug, and retracts
- If it misses (reaches max height), it retracts empty
- 0.5 second cooldown between tongue shots

### Wave System
- Bugs spawn in Galaga-style formations
- Waves get progressively harder with more bugs and tougher types
- Bugs perform dive attacks towards the frog
- Clear all bugs to advance to the next wave
- **Boss Spider** appears every 5 waves (wave 5, 10, 15, etc.)
- **Lives restored** to 3 after completing every 5th wave

### Spider Boss
The Spider boss is a special enemy that appears every 5 waves:
- **Hangs from a web thread** attached to the top of the screen
- **Health scales with wave**: 5 HP at wave 5, 10 HP at wave 10, 15 HP at wave 15, etc.
- **Web Attack**: Like Galaga's tractor beam, the spider shoots a cone-shaped web downward
  - Web extends slowly toward the frog
  - Holds at full extension for almost a second
  - Slowly retracts back up
  - If the web touches the frog, you lose a life!
- Returns slowly to formation after attacking

### Scoring
- Each bug type has a base point value
- Combo system: Catch bugs quickly for bonus points
- Combo multiplier increases with consecutive catches

### Lives
- Start with 3 lives
- Lose a life when a diving bug or spider web hits the frog
- Lives restored to 3 after completing waves 5, 10, 15, etc.
- Game over when all lives are lost

## Debug Console

When paused, press `/` to open the debug console. Available commands:

| Command | Description |
|---------|-------------|
| `/wave #` | Jump to a specific wave number |
| `/heal` | Restore lives to 3 |
| `/kill` | Kill all active bugs on screen |
| `/lives #` | Set lives to a specific number |
| `/score #` | Set score to a specific value |

## Visual Theme

- Night pond setting with moonlit sky
- Twinkling stars and floating fireflies
- Procedurally generated cartoon frog with animations
- Colorful pixel-style bugs with wing animations
- Lily pad platform for the frog
- Spider boss with animated web thread and web attack

## Files

- `frog.py` - Player-controlled frog character
- `tongue.py` - Tongue projectile mechanics
- `bug.py` - Bug enemy types and behaviors (including Spider boss)
- `bug_manager.py` - Wave spawning and formation logic
- `renderer.py` - Background and visual effects
- `ui_manager.py` - Score, lives, and HUD elements
