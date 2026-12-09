import pygame


def build_steps(binds):
    return [

        # Welcome messages
        ("WELCOME TO THE ERGOT SYSTEMS REMOTE DRONE INTERFACE.", None, set(), None),
        ("UNLESS PROMPTED TO USE A SPECIFIC KEY, USE ENTER TO PROCEED THROUGH MESSAGES. PRESS [ENTER].", {pygame.K_RETURN}, set(), None),
        ("THIS TRAINING PROGRAM WILL TEACH YOU THE BASICS OF OPERATING YOUR SHIP.", None, set(), None),

        # Basic movement
        ("TO MOVE YOUR SHIP, USE [W] [A] [S] [D].", {pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d}, set(), None),
        ("TAKE A MOMENT TO GET USED TO IT.", {pygame.K_RETURN}, set(), None),
        (f"TO BRAKE, HOLD [{binds.label('brake')}].", {binds.brake}, set(), None),
        ("IN ADDITION TO ROTATION, PROGRADE AND RETROGRADE THRUST, YOU CAN TRANSLATE AS WELL. HOLD [SHIFT], THEN HOLD [A] OR [D] TO TRANSLATE MOVEMENT.", {pygame.K_LSHIFT, pygame.K_a, pygame.K_d}, set(),
         None),
        ("SOMETIMES, WHEN USING MULTIPLE INSTRUMENTS AT THE SAME TIME, MOVING THROUGH SPACE CAN BE DIFFICULT.", {pygame.K_RETURN}, set(), None),
        (f"TO HELP WITH THIS, YOU CAN TURN ON A VECTOR OVERLAY SO IT IS EASIER TO SEE WHERE YOU ARE MOVING AT A GLANCE. PRESS [{binds.label('toggle_vectors')}] TO TURN IT ON, OR CLICK THE VECTOR OVERLAY BUTTON IN THE PANEL ON THE LEFT.",
         {binds.toggle_vectors}, {'toggle_vectors'}, None),
        (f"THERE IS ALSO AN INERTIAL DAMPENER. IT CONSTANTLY SLOWS THE SHIP DOWN BY A SMALL FACTOR. PRESS [{binds.label('toggle_dampening')}] TO TOGGLE IT ON AND OFF, OR CLICK THE DAMPENER BUTTON IN THE PANEL ON THE LEFT.",
         {binds.toggle_dampening}, {'toggle_dampening'}, None),

        # Navigation
        ("TO HELP KEEP YOUR BEARINGS IN SPACE, THERE IS A NAVIGATION PANEL, WHICH DISPLAYS INFORMATION ABOUT YOUR POSITION.", {pygame.K_RETURN}, set(), None),
        ("YOU SHOULD NOW SEE THE NAVIGATION PANEL.", {pygame.K_RETURN}, {'navcom'}, None),
        ("YOUR SHIP IS ALSO EQUIPPED WITH RADAR. IT SWEEPS THE AREA AROUND YOUR SHIP AND DRAWS THE RETURNS TO YOUR RADAR SCREEN. IT IS VERY USEFUL FOR NAVIGATION. YOU SHOULD NOW SEE THE RADAR PANEL.",
         {pygame.K_RETURN}, {'radar'}, 'set_fuel_normal'),
        (f"TO USE THE RADAR, PRESS [{binds.label('radar_sweep')}].", {binds.radar_sweep}, set(), None),

        # Fuel use
        ("THRUSTING, ROTATING, AND USING INSTRUMENTS ALL BURN FUEL. FUEL USE IS CALLED DRAW. CHECK THE FUEL PANEL NOW.", {pygame.K_RETURN}, {'power'}, None),
        ("TRY TOGGLING SOME INSTRUMENTS OR THRUSTING TO OBSERVE THE CHANGE IN DRAW.", {pygame.K_RETURN}, set(), None),
        ("IF FUEL GETS LOW, A WARNING INDICATOR WILL BEGIN TO FLASH AND A SOUND WILL PLAY. YOU CAN TURN THESE WARNINGS OFF BY CLICKING FAULT ACK ON THE FUEL PANEL.",
         {pygame.K_RETURN}, set(), 'set_low_fuel'),

        # Instruments
        ("THE RADAR SCANNER CONTAINS A RANGED MOVEMENT DETECTOR.", {pygame.K_RETURN}, set(), 'set_fuel_normal'),
        ("WHEN MOVEMENT IS DETECTED, RINGS WILL LIGHT UP ON THE RADAR SCREEN.", {pygame.K_RETURN}, set(), None),
        ("NOTE, IT ONLY TELLS YOU HOW FAR AWAY THE MOVEMENT IS, NOT WHERE IT IS.", {pygame.K_RETURN}, set(), None),
        (f"TO TOGGLE YOUR RANGE BANDS, PRESS [{binds.label('toggle_bands')}].", {binds.toggle_bands}, {'toggle_range_bands'}, None),

        # Laser
        ("YOUR SHIP IS ALSO EQUIPPED WITH A LASER SENSOR. IT SHINES A LASER FROM YOUR SHIP. THE LASER TRAVELS UNTIL IT HITS A SOLID OBJECT. YOU SHOULD NOW SEE THE LASER PANEL.", {pygame.K_RETURN},
         {'laser'}, None),
        (f"TO TURN THE LASER ON, PRESS [{binds.label('toggle_laser')}].", {binds.toggle_laser}, set(), None),
        ("TO MOVE THE LASER, HOLD LEFT CLICK IN THE SHIP WINDOW.", {pygame.K_RETURN}, set(), None),
        ("THE LASER CAN DETECT ENEMY SHIPS, HOWEVER ONLY WHEN YOU PAINT THE TARGET FOR AT LEAST 0.4 SECONDS", {pygame.K_RETURN}, set(), None),
        ("HOWEVER, THE PILOT YOU ARE PAINTING RECEIVES A LASER WARNING.", {pygame.K_RETURN}, set(), None),
        ("WE HAVE SPAWNED AN ASTEROID IN THE TRAINING AREA.", {pygame.K_RETURN}, set(), 'spawn_asteroid'),
        (f"TO LOCK THE BEAM ONTO A TARGET, PRESS [{binds.label('lock_laser')}], OR CLICK LOCK IN THE LASER PANEL. A LOCK ONLY KEEPS THE BEAM ON THE TARGET. MISSILES ARE LAUNCHED AT WHATEVER THE BEAM IS TOUCHING, LOCKED OR NOT.",
         {binds.lock_laser}, set(), None),
        ("NOW FOR THE FUN PART.", None, set(), None),
        (f"WE HAVE SPAWNED A DECOY NEAR YOUR POSITION. PAINT THE TARGET WITH YOUR LASER, THEN PRESS [{binds.label('fire_missile')}] TO FIRE A MISSILE AT IT",
         {binds.fire_missile}, set(), 'spawn_decoy'),
        ("NOTE: THE RADAR CANNOT SEE THROUGH OBJECTS, AND SO OBJECTS CAST SHADOWS SUCH THAT THEY CAN HIDE THINGS BEHIND THEM.", {pygame.K_RETURN}, set(), None),

        # Material assessor
        ("THE RADAR CANNOT DETERMINE WHAT A RETURN IS, AND DRAWS ALL OBJECTS THE SAME WAY ON THE RADAR SCREEN. TO KNOW THE COMPOSITION OF AN OBJECT, WE MUST USE THE MATERIAL ASSESSOR.", {pygame.K_RETURN},
         set(), None),
        (f"YOU SHOULD NOW SEE THE MATERIAL ASSESSOR PANEL. TO USE THE MATERIAL ASSESSOR, SHINE YOUR LASER AT AN OBJECT THAT YOU CAN EITHER SEE IN YOUR SHIP WINDOW OR ON YOUR RADAR PANEL, AND PRESS [{binds.label('material_assessor')}].",
         {binds.material_assessor}, {'material'}, None),
        ("YOU SHOULD NOW SEE THE COMPOSITION OF THE OBJECT. IF THE LASER MOVES OFF OF THE OBJECT DURING THE SCAN, IT WILL INTERRUPT IT. IF YOU NEED TO, TRY AGAIN.", {pygame.K_RETURN}, set(), None),

        ("WELL DONE.", None, set(), None),
        (f"THE SHIP ALSO HAS A MAP SCREEN. PRESS [{binds.label('open_map')}] TO OPEN IT.", {binds.open_map}, set(), None),
        ("THE SHIP ALSO HAS A PROXIMITY SCANNER. IT DRAWS LITTLE POWER, AND IS USED TO DETECT AND ADD THINGS TO THE MAP AND RADAR SCREEN THAT ARE CLOSE BY.", {pygame.K_RETURN}, set(), None),
        ("ALSO NOTE THAT, IF THE PROXIMITY SCANNER IS TURNED OFF, YOU WILL NOT BE ABLE TO SEE AN ENEMY SHIP IF THEY ARE WITHIN VISUAL RANGE.", {pygame.K_RETURN}, set(), None),
        (f"TO TOGGLE THE PROXIMITY SCANNER, PRESS [{binds.label('toggle_crs')}], OR CLICK THE PROXIMITY SCANNER BUTTON IN THE PANEL.", {binds.toggle_crs}, {'toggle_prox_scan'}, None),
        ("WE HAVE ALSO ADDED THE SYS PANEL.", {pygame.K_RETURN}, {'ship_info'}, None),
        ("THE SHIP ALSO CONTAINS SOMETHING CALLED THE DEEP FIELD SCANNER.", {pygame.K_RETURN}, set(), None),
        ("IT SCANS THE ENTIRE MAP IN ONE OF 8 DIRECTIONS, AND RETURNS IF IT SAW AN ENEMY SHIP MOVING, AND ROUGHLY HOW FAR AWAY IT IS.", {pygame.K_RETURN}, set(), None),
        ("WE HAVE ADDED THE DEEP FIELD SCANNER TO YOUR PANEL.", {pygame.K_RETURN}, {'dfs'}, None),
        ("USE IT TO DETERMINE THE DIRECTION THAT AN ENEMY IS RELATIVE TO YOUR POSITION.", {pygame.K_RETURN}, set(), None),
        (f"TO TURN THE SCANNER ON, PRESS [{binds.label('toggle_dfs')}].", {binds.toggle_dfs}, set(), None),
        ("ONCE IT IS ON, THE SCANNER SWEEPS THROUGH THE 8 DIRECTIONS BY ITSELF. THE DIAL IN ITS PANEL SHOWS WHICH WAY IT IS POINTING.", {pygame.K_RETURN}, set(), None),
        ("YOU WILL NOT BE ALONE OUT THERE, AND ENEMY PILOTS WILL BE USING SIMILAR INSTRUMENTS TO FIND YOU.", {pygame.K_RETURN}, set(), None),
        ("[ENTER]", {pygame.K_RETURN}, set(), 'dfs_scan_player'),
        ("YOU WERE JUST SCANNED.", {pygame.K_RETURN}, set(), None),
        ("IF AN ENEMY IS CLOSING IN ON YOUR POSITION, YOU CAN CLOAK YOUR SHIP.", {pygame.K_RETURN}, set(), None),
        (f"USE [{binds.label('cloak_down')}] AND [{binds.label('cloak_up')}] TO TURN THE CLOAKING DOWN OR UP. THE CLOAKING CONTROLS ARE ALSO ON YOUR PANEL.",
         {binds.cloak_down, binds.cloak_up}, {'cloaking'}, None),
        ("WELL DONE.", None, set(), None),
        ("ANOTHER DEFENSE FEATURE YOUR SHIP POSSESSES IS THE ABILITY TO DEPLOY DECOYS.", {pygame.K_RETURN}, set(), None),
        ("IF YOU SUSPECT YOU ARE BEING CLOSED IN ON, YOU CAN USE DECOYS TO THROW A PURSUER OFF YOUR TRAIL.", {pygame.K_RETURN}, set(), None),
        (f"TO DEPLOY A DECOY, PRESS [{binds.label('decoy')}], OR CLICK THE DEPLOY DECOY BUTTON IN THE PANEL.", {binds.decoy}, {'decoy'}, None),
        ("YOUR SHIP ALSO CARRIES A JAMMER. IT PROJECTS A NARROW CONE OF INTERFERENCE THAT DISRUPTS OTHER PILOTS' INSTRUMENTS. YOU SHOULD NOW SEE THE JAMMER PANEL.", {pygame.K_RETURN}, {'jammer'}, None),
        (f"TO TURN THE JAMMER ON, PRESS [{binds.label('toggle_jammer')}]. HOLD THE RIGHT MOUSE BUTTON AND DRAG IN THE SHIP WINDOW TO AIM THE CONE.", {binds.toggle_jammer}, set(), None),
        ("THE JAMMER DRAWS POWER, AND CANNOT BE SWITCHED ON WHEN FUEL IS LOW.", {pygame.K_RETURN}, set(), None),
        ("ANY PILOT INSIDE YOUR CONE AND WITHIN RANGE IS JAMMED. WHEN YOU ARE JAMMED, JAMMING DETECTED APPEARS ON SCREEN, YOUR INSTRUMENTS SHOW INTERFERENCE, AND YOUR LASER MISSES MORE OFTEN.",
         {pygame.K_RETURN}, set(), None),
        ("WELL DONE.", None, set(), None),
        ("YOUR MOST POWERFUL ESCAPE TOOL IS THE BLINK ENGINE. IT IS A FORM OF FTL AND IS FUNCTIONALLY A TELEPORT.", {pygame.K_RETURN}, set(), None),
        ("IN AN EMERGENCY THE COMPUTER CALCULATES A SAFE SPOT AND MOVES YOU THERE, THOUGH YOUR DESTINATION IS VIRTUALLY RANDOM.", {pygame.K_RETURN}, set(), None),
        (f"TO BLINK, PRESS [{binds.label('blink')}], OR CLICK THE BLINK BUTTON IN THE PANEL.", {binds.blink}, {'blink'}, None),
        ("WELL DONE.", None, set(), None),
        (f"TO TURN ALL FUEL DRAWING DEVICES OFF AT ONCE, PRESS [{binds.label('silent')}]. THIS FUNCTION IS CALLED SILENT, AND YOU CAN ALSO CLICK THE SILENT BUTTON IN THE PANEL.", {binds.silent}, {'silent'}, None),
        ("IF YOU RUN LOW ON FUEL, NEED MORE MISSILES, OR NEED TO REPAIR YOUR HULL, YOU CAN MINE ASTEROIDS TO REFUEL, RESTOCK, AND REPAIR.", {pygame.K_RETURN}, {'toggle_mining'}, None),
        ("FOR FUEL, LOOK FOR AN ICY ASTEROID. FOR MISSILES, LOOK FOR METALLIC ASTEROIDS. FOR HULL, LOOK FOR SEMI-METALLIC ASTEROIDS.", {pygame.K_RETURN}, set(), None),
        ("REMEMBER, YOU CAN USE YOUR MATERIAL ASSESSOR TO ASSESS ASTEROIDS BEYOND VISUAL RANGE.", {pygame.K_RETURN}, set(), None),
        (f"WE HAVE SET YOUR FUEL TO HALF. FIND AN ICY ASTEROID AND MINE IT BY PRESSING [{binds.label('mining_laser')}].", {binds.mining_laser}, set(), 'set_fuel_half'),
        ("CONGRATULATIONS, YOU HAVE COMPLETED THE ERGOT SYSTEMS REMOTE DRONE TRAINING PROGRAM.", {pygame.K_RETURN}, set(), None),
        ("", {pygame.K_RETURN}, set(), 'show_certificate'),
        ("", {pygame.K_RETURN}, set(), 'menu')
    ]
