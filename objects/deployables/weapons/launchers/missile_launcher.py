from objects.deployables.weapons.launchers.weapon import Weapon


class MissileLauncher(Weapon):
    kind = 'missile'
    cooldown = 2
    ammo = 10
   