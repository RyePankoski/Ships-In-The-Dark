DONE:
~~— The radiation detected warning needs to distinguish between others and the player. [RADIATION BUILDING UP!] v [RADIATION DETECTED]~~
~~— Low fuel cap not working.~~
~~— Other instruments gated behind low fuel, to make low fuel more dangerous.~~
~~— When hitting z, the cloak doesn't turn off.~~
~~— The controls screen is totally incorrect.~~
~~— All buttons are wrong on the hud.~~
~~— The replay lines need some way of communicating passed time. Maybe the line fades.~~
~~— Add a ready up button to the lobby.~~
~~— Ensure players do not spawn near each other.~~
~~— The decoys need to be resupplied alongside missiles.~~
~~— Mining yield is too low, bump that value (for fuel).~~

EASY:
N/A

MEDIUM:
— Players report that the jamming is not very effective. My idea is it makes the player jamming you invisible.
— Players think mines would be a cool addition. They don't show up on any instrument, but can be seen. They are partly cloaked.
— More events need to be added to the replay, like when a missile was fired, and if a person was hit.
— When someone leaves, their historic position data is lost, and we cant see where they went.
— The spectating is broken; you can't see people doing stuff unless they are moving? Unsure, haven't seen the bug myself.
— The wreckage of enemy players trips the dfs scan and the radar range rings.
— The end of the game is a little broken, sometimes players break back into play.
— Reward for looting wreckage of players. Maybe a full ship reset, full fuel, full missiles, decoys, chaff.
— Kame-kaze mode, if the player chooses, they can start a timer and rush an enemy exploding to damage them.
— There needs to be a way to break the lock on by a missile. Maybe chaff which has some % of breaking the lock.
HARD:
— Game-mode: Players respawn, whoever has most kills wins.
— Machine gun, maybe. Players like the idea, but I'm not sold.

Bugs, fix these first

- #5 End of game: players break back into play. This is probably a state-machine hole between "match over" and the after-action state. It's also the one most likely to ruin a 6-player game.
- #14 Z doesn't turn off cloak, #15 controls screen wrong, #16 HUD buttons mislabeled. These are three reports of one problem: the labels and manual have drifted from the real bindings. Your CLAUDE.md
  note says clickables register in the draw call. If the labels are generated from the same source as the  
  bindings, they can't drift, so check whether they are.
- #22 Low fuel cap not working. This one needs a repro.
- #10 Wreckage trips DFS and radar range rings. Wreckage is probably being counted as a ship-class contact. It's a filter fix.
- #9 Spectate bug. The "only when moving" hint suggests spectating relies on contact/detection data instead of true world state. Spectators should bypass fog entirely.
- #19 Spawns near each other. Easy fix, but it matters more with 6 players.

Small and clearly good

- #6 Ready-up button.
- #20 Radiation warning wording. Own vs. others.
- #8 Decoys resupplied with missiles. This is a one-line rule change.
- #7 Mining yield up. This is a tuning change. Worth noting that #4 (wreckage looting gives a full reset) will also change the fuel economy.

Replay (#11, #12,
#13)                                                                                                                                                                                                                                                                                            
These share one data model. Per-player position history needs to outlive disconnects (#11). Event markers (fired, hit) go on the same timeline (#12), and fading by age (#13) is just a draw rule on
top. I'd design them together.

Features

- #4 Wreckage loot. I like it. It gives a kill a physical reward and a reason to go to the corpse, which fits your "weapons feed the ecosystem" principle. The risk is a snowball: the winner gets fully
  reset while the loser has nothing. Consider a partial refill, or making looting slow and loud, so it     
  carries a risk.
- #3 Chaff to break missile lock. Needed, because right now missiles may have no counter beyond decoys. Make it a probability, as the note says. It could also be the use for the jammer in #17.
- #17 Jamming makes the jammer invisible to you. I think this is the right direction. "Less effective" is hard to feel, while "that player disappears from my instruments" is concrete. It also ties
  into detection, which is what you want.
- #18 Mines. They fit the ecosystem: visible by eye but not on instruments, and partly cloaked. They connect to the detection and cloak systems, so they pass your test.
- #21 Deathmatch with respawns. Fine, but it needs #5 fixed first, since respawn logic touches the same end-of-game state.
- #2 Kamikaze. It's fun, but I'd wait. It overlaps with missiles and the mining vessel.
- #1 Machine gun. I agree with you not to commit. "Players like the idea" isn't enough. It only passes your rule if it uses power or heat and interacts with detection (a muzzle flash that reveals the
  shooter, for example).
