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
~~— Players report that the jamming is not very effective. My idea is it makes the player jamming you invisible.~~~~
~~— The spectating is broken; you can't see people doing stuff unless they are moving? Unsure, haven't seen the bug myself.~~
~~— The wreckage of enemy players trips the dfs scan and the radar range rings.~~
~~— Reward for looting wreckage of players. Maybe a full ship reset, full fuel, full missiles, decoys, chaff.~~
~~— Spectate the player can just move around and do what they want, no following others, and can zoom all the way out if they want.~~
~~- Teams~~
~~— Copy and paste~~
~~— There needs to be a way to break the lock on by a missile. Maybe chaff which has some % of breaking the lock.~~
~~— Rebind the controls so they are grouped around WASD~~
~~— Make cloaking worse, can never be totally invisible~~
~~— Config file for custom keybinds between releases~~
~~— More missiles, go to 10.~~
~~— You can TP into derelicts~~
~~— The models are fucked up and jittery in the spectated camera.~~
~~— Hide the cmd prompt when the game is running~~
~~— The replay auto starts, and autoplay. Basically, make the replay screen, the post-game screen.~~
~~— Make the hitbox for the laser scale with distance up to 100, down to a true scale.~~

~~— Make the dfs scanner also an octagon around the ship in the ship window. Rather large.~~

~~— Make the translation absolute, not relative~~
~~— Brake does not work in mp.~~
~~— Interference range is too large~~
~~— Make jamming not reduce your visibility.~~
~~— Corpses show up on the range bands~~
~~— Give the spectate mode a gods eye map that shows everywhere wherever they are + a box that shows the spectate camera.~~
~~— When the game ends, cut all active sound effects and reset ships to 100% health~~
~~— Corpses need to be the right sprite in spectate~~
~~— The low fuel throttled speed is too low
— Max speed is too low~~
~~— The mining laser animation is on pos_x and pos_y instead of rect.center~~
~~— Finish adding events to the replay, decoys, missiles, deaths, mining.~~
~~— The blink dotted lines are often wrong, and it draws a solid line across the map.~~
~~— Teammates seem unable to destroy asteroids in teams mode.~~
~~— Going oob hurts the player and eventually kills them.~~
~~— When someone leaves the match, their corpse disappears.~~
~~— When someone leaves, their historic position data is lost, and we can't see where they went.~~
~~— Radar does not delete blips, just updates them~~

IN PROGRESS:
— More events need to be added to the replay, like when a missile was fired and if a person was hit.

EASY:
— Make the game use an asset folder that lives next to the exe.

MEDIUM:
— add an escape menu higher up, in the client, so it can be used anywhere
— Log dump file for errors
— When your team wins, it should show a screen that says who won, before moving to the replay end screen.
— Players think mines would be a cool addition. They don't show up on any instrument, but can be seen. They are partly cloaked.

HARD:
— Give the player the option to choose where they will blink on the map, but make its accuracy scale with distance. Long range blinks are very inaccurate.
— The end game is fragile, and you sometimes get stuck in the replay screen.
— Game-mode: Players respawn, whoever has most kills wins.

— Make the world, main_scene, and ship itself stop using constants for max fuel and the like. Moving to a different ship types system will require that the constructor of subclasses can set their own
fuel.

REJECTED FOR NOW/UNSURE:
— Kame-kaze mode, if the player chooses, they can start a timer and rush an enemy exploding to damage them.
— Machine gun, maybe. Players like the idea, but I'm not sold.
— Shields? Absorbs one missile, you have one charge.
— Asteroids with resources are not drawn on the replay
— Friendly need to not show up on the dfs scan.




