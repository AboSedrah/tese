# Frog Feast 🐸

A Galaga-inspired arcade game where you control a hungry frog catching bugs with its tongue!

## Concept

You are a frog sitting on a lily pad at the bottom of a moonlit pond. Swarms of bugs descend from the night sky in Galaga-style formations. Use your pointing finger to move the frog left and right, and catch bugs with your automatically-firing tongue!

## Controls

- **Point with your index finger** - Move your finger left/right to control the frog's horizontal position
- **Tongue fires automatically** - Every 0.5 seconds, the frog's tongue shoots straight up
- **P** - Pause the game
- **ESC** - Return to menu
- **ENTER** - Restart after game over

## Bug Types

| Bug | Health | Points | Behavior |
|-----|--------|--------|----------|
| 🪰 Fly | 1 | 100 | Basic enemy, simple dive patterns |
| 🦟 Mosquito | 1 | 200 | Faster, erratic movement during dives |
| 🪲 Beetle | 2 | 300 | Tanky, takes 2 tongue hits to catch |
| 🐝 Wasp | 1 | 400 | Aggressive, tracks player while diving |
| 🦋 Moth (Boss) | 3 | 1000 | Large boss, appears every 5 waves |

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
- Boss moths appear every 5 waves

### Scoring
- Each bug type has a base point value
- Combo system: Catch bugs quickly for bonus points
- Combo multiplier increases with consecutive catches

### Lives
- Start with 3 lives
- Lose a life when a diving bug hits the frog
- Game over when all lives are lost

## Visual Theme

- Night pond setting with moonlit sky
- Twinkling stars and floating fireflies
- Procedurally generated cartoon frog with animations
- Colorful pixel-style bugs with wing animations
- Lily pad platform for the frog

## Files

- `frog.py` - Player-controlled frog character
- `tongue.py` - Tongue projectile mechanics
- `bug.py` - Bug enemy types and behaviors
- `bug_manager.py` - Wave spawning and formation logic
- `renderer.py` - Background and visual effects
- `ui_manager.py` - Score, lives, and HUD elements
