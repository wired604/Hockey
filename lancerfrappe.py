#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LANCER FRAPPÉ — hockey 16-bit à la NHL 94.

Caméra en perspective (style « mode 7 » de la Super Nintendo). Par défaut, vue télé de côté à la
FIFA : les filets à gauche et à droite, la caméra glisse avec le jeu. Dans les réglages : vue
verticale classique, ou vue verticale qui pivote quand la rondelle franchit une ligne bleue.

Un seul fichier, pygame ou pygame-ce. Tout le pixel art et tous les sons sont générés par le code.
Contrôles :
  Sans la rondelle, Passe = poke check et Tir = plaquage.
  Clavier  : flèches ou WASD = patiner ; Z / J = passe ; X / K / Espace = tir (tenir pour un lancer frappé) ;
             C / L / Maj gauche = changer de joueur ; Entrée / Échap = pause ; F11 = plein écran
  2 joueurs: J1 = WASD + F (passe) G (tir) R (changer) ; J2 = flèches + . (passe) / (tir) , (changer)
  Manette  : stick gauche / croix = patiner ; A = passe ; X, B ou gâchette droite = tir ;
             Y, LB, RB ou gâchette gauche = changer de joueur ; Start = pause
  Tactile  : stick flottant à gauche ; boutons PASSE/POKE, TIR/PLAQUE et CHANGE à droite ; II = pause
"""
import os, sys, math, random, json, array

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame

VERSION = '0.9-sm2'
ANDROID = ('ANDROID_ARGUMENT' in os.environ or 'ANDROID_PRIVATE' in os.environ
           or hasattr(sys, 'getandroidapilevel'))

# ============================================================== PATINOIRE (unités monde : 1 = 0,5 pied)
RW, RL = 170, 400          # largeur, longueur
CR = 40                    # rayon des coins
CX = RW / 2
GL_TOP, GL_BOT = 22, 378   # lignes de but
BL_TOP, BL_BOT = 150, 250  # lignes bleues
NET_HW, NET_D, CROSSBAR = 6, 8, 8
WALL_H = 10
PR, GR, PKR = 5.0, 7.0, 1.4   # rayons : patineur, gardien, rondelle
PX, PY = 70, 96               # marge (gradins) autour de la patinoire dans la texture
TW, TH = RW + 2 * PX, RL + 2 * PY
FO_DOTS = [(CX - 44, 62), (CX + 44, 62), (CX - 44, 338), (CX + 44, 338)]

# ============================================================== CAMÉRA « MODE 7 »
Q = 2                         # densité de pixels : l'image interne a 2 fois plus de pixels qu'en v0.4
TQ = 2                        # pixels de texture de patinoire par unité monde
SH = 224 * Q                  # hauteur interne de l'image (la largeur suit le format de l'écran)
SW_MIN, SW_MAX = 300 * Q, 560 * Q
HY = -336.0 * Q               # horizon (au-dessus de l'image)
FS = 597.0 * Q                # échelle latérale
KK = 167160.0 * Q             # hauteur caméra x focale
S_MID = 1.6 * Q               # échelle « native » des sprites
TROW = 140 * Q                # rangée de l'écran où se place la cible de la caméra
D0 = KK / (TROW - HY)         # distance au sol caméra -> cible
FPS = 60
BAND = 3                      # rangées par bande de rendu du sol

ROLES = ['C', 'LW', 'RW', 'LD', 'RD', 'G']
LANE = {'C': 0, 'LW': -42, 'RW': 42, 'LD': -30, 'RD': 30, 'G': 0}
MARK = {'C': 'C', 'LW': 'RW', 'RW': 'LW'}

DIFF = dict(speed=(0.9, 1.0, 1.06), aim=(1.6, 1.0, 0.72), aggr=(0.45, 1.0, 1.7), goalie=(0.9, 1.0, 1.04),
            hgoalie=(1.05, 1.0, 0.97), steal=(0.55, 1.0, 1.45), faceoff=(0.32, 0.5, 0.64))

# Les 8 maisons mères du Sous-Monde (mêmes couleurs, noms et armes que dans Sous-Monde et Nitro-Tunnels).
# boots : 'roller' (adhérence, accélère vite) ou 'hover' (plus vite en pointe, dérape) ; tough : points de vie ;
# armor : divise les dégâts reçus ; aggr : envie de frapper ; size : taille des sprites.
TEAMS = [
    dict(key='orvane', city='Orvane', name='Ferrailleurs', ab='ORV', c1=(235, 125, 40), c2=(115, 78, 56), c3=(240, 220, 160),
         sk=1.00, sh=1.02, gk=1.00, boots='roller', tough=1.0, armor=1.0, aggr=1.0, size=1.0,
         melee=['maul', 'knife', 'sawblade', 'hammer'],
         names=['Kragg', 'Dutch', 'Harl', 'Varn', 'Slag', 'Brik', 'Torque', 'Mako', 'Jax', 'Rivet', 'Stahl', 'Cinder', 'Dozer', 'Pike']),
    dict(key='velque', city='Velque', name='Ombres', ab='VEL', c1=(150, 95, 240), c2=(50, 48, 92), c3=(200, 200, 240),
         sk=1.02, sh=1.00, gk=1.02, boots='hover', tough=0.9, armor=1.0, aggr=0.8, size=1.0,
         melee=['stiletto', 'knife', 'shockstave', 'shiver'],
         names=['Silas', 'Vesper', 'Nyx', 'Corvin', 'Mordt', 'Sable', 'Ezra', 'Murmure', 'Lucan', 'Thane', 'Vex', 'Orrin', 'Shade', 'Quill']),
    dict(key='esmere', city='Esmère', name='Vipères', ab='ESM', c1=(255, 90, 170), c2=(54, 120, 84), c3=(70, 235, 135),
         sk=1.06, sh=1.00, gk=0.98, boots='hover', tough=0.9, armor=1.0, aggr=1.25, size=0.97,
         melee=['powersword', 'shockwhip', 'stilettosword', 'knife'],
         names=['Vyxen', 'Kaela', 'Nyra', 'Sorsha', 'Ilse', 'Rhia', 'Zara', 'Thessa', 'Mirelle', 'Jynx', 'Aspa', 'Dahlia', 'Lyss', 'Ravenna']),
    dict(key='karrak', city='Karrak', name='Colosses', ab='KAR', c1=(255, 165, 30), c2=(120, 62, 28), c3=(60, 40, 30),
         sk=0.93, sh=1.04, gk=1.00, boots='roller', tough=1.45, armor=1.0, aggr=1.3, size=1.13,
         melee=['hammer', 'maul', 'poweraxe', 'powerhammer'],
         names=['Krug', 'Gorr', 'Brakk', 'Thunn', 'Varg', 'Drogg', 'Magnus', 'Bull', 'Slab', 'Grudd', 'Korg', 'Torr', 'Hakk', 'Brunt']),
    dict(key='teknar', city='Teknar', name='Câblés', ab='TEK', c1=(70, 225, 170), c2=(225, 235, 248), c3=(40, 90, 120),
         sk=1.03, sh=1.05, gk=1.02, boots='hover', tough=0.85, armor=1.1, aggr=0.75, size=1.0,
         melee=['shockstave', 'powersword', 'knife'],
         names=['Aldric', 'Teslar', 'Corvin', 'Hale', 'Maxim', 'Oren', 'Varek', 'Lucan', 'Dessel', 'Ryker', 'Solan', 'Tavish', 'Quill', 'Emrik']),
    dict(key='cendrin', city='Cendrin', name='Cierges noirs', ab='CEN', c1=(200, 40, 40), c2=(240, 215, 150), c3=(40, 34, 30),
         sk=1.00, sh=0.99, gk=1.01, boots='roller', tough=1.05, armor=1.0, aggr=1.2, size=1.0,
         melee=['sawblade', 'maul', 'hammer', 'knife'],
         names=['Ezekiel', 'Malachi', 'Josiah', 'Abner', 'Obadiah', 'Tobias', 'Zebediah', 'Amos', 'Nahum', 'Jeremiah', 'Silas', 'Enoch', 'Gideon', 'Thaddeus']),
    dict(key='vigile', city='Vigiles', name='Prévôts', ab='VIG', c1=(80, 135, 255), c2=(225, 230, 245), c3=(30, 40, 70),
         sk=0.97, sh=1.00, gk=1.04, boots='roller', tough=1.1, armor=1.35, aggr=0.9, size=1.03,
         melee=['shockbaton', 'maul', 'shockstave'],
         names=['Varrus', 'Drake', 'Holt', 'Kessler', 'Brandt', 'Marek', 'Sorn', 'Tyrell', 'Voss', 'Hale', 'Crane', 'Radek', 'Stroud', 'Gant']),
    dict(key='ratfolk', city='Ratfolk', name='Rats du Puits', ab='RAT', c1=(130, 215, 65), c2=(105, 84, 62), c3=(220, 200, 150),
         sk=1.08, sh=0.97, gk=0.98, boots='roller', tough=0.85, armor=1.0, aggr=1.1, size=0.92, rat=True,
         melee=['knife', 'stiletto', 'sawblade'],
         names=['Skritch', 'Gnawz', 'Squeek', 'Vermine', 'Fangz', 'Rongeur', 'Moustache', 'Kratt', 'Grignote', 'Snikk', 'Rataille', 'Croûte']),
]

# Armes de corps à corps (noms et dégâts repris de Sous-Monde). reach : portée (unités monde) ; cd : temps entre deux coups ;
# kb : recul infligé ; stun : temps au sol ; shock : arme à décharge ; glow : arme énergétique ; poison : ralentit (s)
WEAPONS = {
    'knife': dict(fr='Couteau de combat', en='Combat knife', dmg=(2, 3), reach=10, cd=0.45, kb=45, stun=0.35, col=(220, 220, 230)),
    'stiletto': dict(fr='Stylet toxique', en='Toxic stiletto', dmg=(3, 4), reach=10, cd=0.5, kb=35, stun=0.35, poison=3.0, col=(150, 240, 120)),
    'maul': dict(fr='Masse', en='Maul', dmg=(3, 5), reach=11, cd=0.8, kb=95, stun=0.65, col=(150, 140, 130)),
    'sawblade': dict(fr='Lame-scie', en='Sawblade', dmg=(4, 6), reach=12, cd=0.8, kb=60, stun=0.5, col=(210, 210, 200)),
    'hammer': dict(fr='Marteau à deux mains', en='Two-handed hammer', dmg=(5, 8), reach=13, cd=1.25, kb=135, stun=0.95, col=(120, 110, 100)),
    'shockstave': dict(fr='Bâton à décharge', en='Shock stave', dmg=(3, 5), reach=14, cd=0.75, kb=50, stun=1.1, shock=True, col=(110, 200, 255)),
    'shockbaton': dict(fr='Matraque à décharge', en='Shock baton', dmg=(3, 4), reach=11, cd=0.6, kb=50, stun=0.9, shock=True, col=(110, 200, 255)),
    'shockwhip': dict(fr='Fouet à décharge', en='Shock whip', dmg=(2, 4), reach=18, cd=0.9, kb=30, stun=1.0, shock=True, col=(110, 200, 255)),
    'shiver': dict(fr='Lame frisson', en='Shiver blade', dmg=(4, 6), reach=12, cd=0.7, kb=50, stun=0.5, col=(190, 220, 255)),
    'powersword': dict(fr='Épée énergétique', en='Power sword', dmg=(4, 6), reach=13, cd=0.7, kb=60, stun=0.55, glow=True, col=(120, 220, 255)),
    'stilettosword': dict(fr='Épée-stylet', en='Stiletto sword', dmg=(4, 5), reach=12, cd=0.6, kb=45, stun=0.45, poison=2.0, col=(150, 240, 120)),
    'poweraxe': dict(fr='Hache énergétique', en='Power axe', dmg=(5, 7), reach=12, cd=1.0, kb=105, stun=0.75, glow=True, col=(255, 170, 70)),
    'powerhammer': dict(fr='Marteau énergétique', en='Power hammer', dmg=(5, 8), reach=13, cd=1.2, kb=145, stun=1.0, glow=True, col=(255, 140, 60)),
}
VENTS = [(-12, 70), (-12, 330), (RW + 12, 95), (RW + 12, 305), (CX - 45, -12), (CX + 45, RL + 12), (RW + 12, 200)]
BAM = ['BAM !', 'CRAC !', 'POW !', 'BOUM !']
ROLE_FR = {'C': 'C', 'LW': 'AG', 'RW': 'AD', 'LD': 'DG', 'RD': 'DD', 'G': 'G'}


def team_roster(ti):
    """Numéros et noms (toujours les mêmes pour une maison)."""
    T = TEAMS[ti]
    rng = random.Random(ti * 977 + 13)
    nums = rng.sample(range(2, 98), 5) + [rng.choice([1, 30, 31, 35, 33])]
    names = rng.sample(T['names'], 6)
    return [(role, nums[i], names[i], T['sk'] * rng.uniform(0.96, 1.04)) for i, role in enumerate(ROLES)]


def default_loadout(ti):
    m = TEAMS[ti]['melee']
    return [m[i % len(m)] for i in range(5)]


ADS = [('VERT-MIAM', (40, 150, 60), (240, 250, 200)), ('NITRO-COLA', (190, 30, 40), (255, 240, 240)),
       ('SOUS-MONDE', (40, 40, 48), (230, 170, 60)), ('NITRO-TUNNELS', (30, 30, 36), (120, 230, 255))]

TXT = {
    'fr': dict(
        title='LANCER FRAPPÉ', sub='LIGUE DU SOUS-MONDE', ko='HORS DE COMBAT !', loadout='VESTIAIRE', side='ÉQUIPE',
        kos='K.-O.', weapon='ARME', back_in='{} revient au jeu', play1='MATCH CONTRE L\'ORDI', play2='2 JOUEURS', demo='DÉMO ORDI CONTRE ORDI',
        settings='RÉGLAGES', quit='QUITTER', home='DOMICILE', away='VISITEUR', plen='PÉRIODES', diff='DIFFICULTÉ',
        start='COMMENCER', back='RETOUR', easy='FACILE', normal='NORMAL', hard='DIFFICILE', lang='LANGUE', music='MUSIQUE',
        sfx='EFFETS SONORES', ctrlmode='CONTRÔLES', ctrl_simple='TACTILE SIMPLIFIÉ', ctrl_classic='CLASSIQUES', speed='VITESSE DU JEU',
        slow='LENTE', fast='RAPIDE', zoom='ZOOM', cam='CAMÉRA', cam_side='TÉLÉ (DE CÔTÉ)', cam_zone='PIVOT AUX LIGNES BLEUES', cam_fixed='VERTICALE',
        autosw='CHANGEMENT AUTO', radar='RADAR', on='OUI', off='NON', goal='BUT !', save='ARRÊT !', post='POTEAU !',
        shots='TIRS', hits='MISES EN ÉCHEC', resume='REPRENDRE', quitm='QUITTER LE MATCH', pause='PAUSE',
        endp='FIN DE LA {} PÉRIODE', endot='FIN DE LA PROLONGATION', press='APPUIE POUR CONTINUER', stars='LES TROIS ÉTOILES',
        final='FINAL', finalot='FINAL (PROL.)', tie='MATCH NUL', ot='PROL.', minutes='{} MIN', you='TOI', cpu='ORDI',
        p1='J1', p2='J2', ast='Passes : {}', goalby='{}  ({})', saves='{} arrêts', ctrl='CONTRÔLES',
        ghelp=['Touche un coéquipier : passe  ·  Glisse vers le filet : tir',
               'Touche un adversaire : coup d\'arme  ·  Glisse : plaquage  ·  Rondelle : poke',
               'Touche un des tiens : changer  ·  Glisse à gauche : diriger'],
        help=['Patiner : flèches / WASD / stick', 'Passe : Z / J / A    Tir : X / K / Espace / X-B (tenir = frappé)',
              'Sans la rondelle : Passe = poke check, Tir = plaquage, V / I / Y = coup d\'arme', 'Changer de joueur : C / L / Maj / LB-RB',
              'Tenir Tir pendant une passe = tir sur réception', 'Pause : Entrée / Échap / Start'],
        ordinal=lambda n: '1RE' if n == 1 else '%dE' % n, per=lambda n: '%de' % n if n > 1 else '1re'),
    'en': dict(
        title='LANCER FRAPPÉ', sub='UNDERHIVE LEAGUE', ko='OUT OF ACTION!', loadout='LOCKER ROOM', side='TEAM',
        kos='K.O.', weapon='WEAPON', back_in='{} is back', play1='PLAY VS CPU', play2='2 PLAYERS', demo='CPU VS CPU DEMO',
        settings='SETTINGS', quit='QUIT', home='HOME', away='AWAY', plen='PERIODS', diff='DIFFICULTY',
        start='START', back='BACK', easy='EASY', normal='NORMAL', hard='HARD', lang='LANGUAGE', music='MUSIC',
        sfx='SOUND FX', ctrlmode='CONTROLS', ctrl_simple='SIMPLE TOUCH', ctrl_classic='CLASSIC', speed='GAME SPEED',
        slow='SLOW', fast='FAST', zoom='ZOOM', cam='CAMERA', cam_side='TV (SIDE VIEW)', cam_zone='FLIP AT BLUE LINES', cam_fixed='VERTICAL',
        autosw='AUTO SWITCH', radar='RADAR', on='ON', off='OFF', goal='GOAL!', save='SAVE!', post='POST!',
        shots='SHOTS', hits='HITS', resume='RESUME', quitm='QUIT MATCH', pause='PAUSED',
        endp='END OF {} PERIOD', endot='END OF OVERTIME', press='PRESS TO CONTINUE', stars='THREE STARS',
        final='FINAL', finalot='FINAL (OT)', tie='TIE GAME', ot='OT', minutes='{} MIN', you='YOU', cpu='CPU',
        p1='P1', p2='P2', ast='Assists: {}', goalby='{}  ({})', saves='{} saves', ctrl='CONTROLS',
        ghelp=['Tap a teammate: pass  ·  Swipe toward the net: shoot',
               'Tap an opponent: weapon strike  ·  Swipe: body check  ·  Puck: poke',
               'Tap one of yours: switch  ·  Drag on the left: steer'],
        help=['Skate: arrows / WASD / stick', 'Pass: Z / J / A    Shoot: X / K / Space / X-B (hold = slapshot)',
              'Without the puck: Pass = poke check, Shoot = body check, V / I / Y = weapon strike', 'Switch player: C / L / Shift / LB-RB',
              'Hold Shoot during a pass = one-timer', 'Pause: Enter / Esc / Start'],
        ordinal=lambda n: {1: '1ST', 2: '2ND', 3: '3RD'}.get(n, '%dTH' % n), per=lambda n: {1: '1st', 2: '2nd', 3: '3rd'}.get(n, '%dth' % n)),
}


# ============================================================== UTILITAIRES
def clamp(v, a, b): return a if v < a else b if v > b else v
def lerp(a, b, t): return a + (b - a) * t
def norm(x, y):
    d = math.hypot(x, y)
    return (x / d, y / d, d) if d > 1e-6 else (0.0, 0.0, 0.0)
def angdiff(a, b): return (b - a + math.pi) % (2 * math.pi) - math.pi
def shade(c, f): return tuple(clamp(int(v * f), 0, 255) for v in c)
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))
def lerp_pt(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def goal_y(end): return GL_TOP if end == 0 else GL_BOT
def into(end): return 1 if end == 0 else -1     # direction (en y) du filet vers la glace


def rink_clamp(x, y, r):
    """Garde un cercle de rayon r dans la patinoire aux coins arrondis. Retourne x, y, nx, ny, touché (n = vers l'intérieur)."""
    R = CR - r
    ccx = CR if x < CR else (RW - CR if x > RW - CR else None)
    ccy = CR if y < CR else (RL - CR if y > RL - CR else None)
    if ccx is not None and ccy is not None:
        dx, dy = x - ccx, y - ccy
        d = math.hypot(dx, dy)
        if d > R:
            nx, ny = -dx / d, -dy / d
            return ccx - nx * R, ccy - ny * R, nx, ny, True
        return x, y, 0.0, 0.0, False
    nx = ny = 0.0
    hit = False
    if x < r: x, nx, hit = r, 1.0, True
    elif x > RW - r: x, nx, hit = RW - r, -1.0, True
    if y < r: y, ny, hit = r, 1.0, True
    elif y > RL - r: y, ny, hit = RL - r, -1.0, True
    return x, y, nx, ny, hit


def net_box(e, pad=0.0):
    gy = goal_y(e)
    x0, x1 = CX - NET_HW - 1 - pad, CX + NET_HW + 1 + pad
    if e == 0: return x0, gy - NET_D - pad, x1, gy + pad
    return x0, gy - pad, x1, gy + NET_D + pad


def data_dir():
    d = os.environ.get('ANDROID_PRIVATE')
    if d: return d
    d = os.path.join(os.path.expanduser('~'), '.lancerfrappe')
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except Exception:
        return os.path.dirname(os.path.abspath(__file__))


CFG_DEFAULT = dict(cfgv=2, ctrl='simple' if ANDROID else 'classic', speed=1, zoom=1 if ANDROID else 0, lang='fr', music=True, sfx=True, cam='side', autosw=True, radar=True, plen=3, diff=1, home=0, away=1)


def load_cfg():
    c = dict(CFG_DEFAULT)
    try:
        with open(os.path.join(data_dir(), 'reglages.json'), encoding='utf-8') as f:
            c.update(json.load(f))
    except Exception:
        pass
    if c.get('cfgv', 1) < 2 or c.get('cam') not in ('side', 'fixed', 'zone'):
        c['cam'] = 'side'           # v0.4 : la caméra télé (de côté) devient celle par défaut
        c['cfgv'] = 2
    return c


def save_cfg(c):
    try:
        with open(os.path.join(data_dir(), 'reglages.json'), 'w', encoding='utf-8') as f:
            json.dump(c, f)
    except Exception:
        pass


# ============================================================== SON (tout synthétisé)
class Audio:
    SR = 22050

    def __init__(s, cfg):
        s.cfg = cfg
        s.ok = False
        s.snd = {}
        s.music = {}
        s.mchan = None
        s.cur = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(s.SR, -16, 1, 512)
            fr, _, s.ch = pygame.mixer.get_init()
            s.SR = fr
            pygame.mixer.set_num_channels(16)
            s.mchan = pygame.mixer.Channel(15)
            pygame.mixer.set_reserved(1)
            s.ok = True
        except Exception:
            s.ok = False

    def mk(s, buf, vol=1.0):
        a = array.array('h', (int(clamp(v * vol, -1.0, 1.0) * 30000) for v in buf))
        if s.ch == 2:
            b = array.array('h', [0]) * (len(a) * 2)
            b[0::2] = a
            b[1::2] = a
            a = b
        return pygame.mixer.Sound(buffer=a.tobytes())

    def build(s):
        if not s.ok: return
        SR = s.SR
        rnd = random.Random(7)
        R = rnd.random

        def env(n, a, d):
            na = max(1, int(a * SR))
            return [min(1.0, i / na) * math.exp(-i / (d * SR)) for i in range(n)]

        def noise(dur, d, lp=0.5, a=0.002):
            n = int(dur * SR)
            e = env(n, a, d)
            o = []
            y = 0.0
            for i in range(n):
                y += lp * ((R() * 2 - 1) - y)
                o.append(y * e[i])
            return o

        def tone(f, dur, d, wave='sin', a=0.003, vib=0.0, vf=6.0):
            n = int(dur * SR)
            e = env(n, a, d)
            o = []
            ph = 0.0
            for i in range(n):
                ff = f * (1 + vib * math.sin(2 * math.pi * vf * i / SR))
                ph += ff / SR
                p = ph % 1.0
                if wave == 'sin': v = math.sin(2 * math.pi * p)
                elif wave == 'sq': v = 1.0 if p < 0.5 else -1.0
                elif wave == 'saw': v = 2 * p - 1
                else: v = 4 * abs(p - 0.5) - 1
                o.append(v * e[i])
            return o

        def add(*bufs):
            n = max(len(b) for b in bufs)
            o = [0.0] * n
            for b in bufs:
                for i, v in enumerate(b): o[i] += v
            return o

        s.snd['pass'] = s.mk(add(noise(0.05, 0.012, 0.9), tone(520, 0.06, 0.02)), 0.5)
        s.snd['wrist'] = s.mk(add(noise(0.08, 0.02, 0.9), tone(300, 0.08, 0.025)), 0.7)
        s.snd['slap'] = s.mk(add(noise(0.16, 0.035, 0.95), tone(120, 0.16, 0.05, 'tri')), 0.95)
        s.snd['post'] = s.mk(add(tone(1320, 0.6, 0.18), tone(2650, 0.6, 0.09), noise(0.04, 0.01, 0.9)), 0.55)
        s.snd['board'] = s.mk(add(tone(80, 0.16, 0.05, 'tri'), noise(0.12, 0.03, 0.3)), 0.7)
        s.snd['hit'] = s.mk(add(tone(62, 0.25, 0.09, 'tri'), noise(0.22, 0.06, 0.25)), 1.0)
        s.snd['pad'] = s.mk(add(tone(180, 0.1, 0.03, 'tri'), noise(0.1, 0.025, 0.4)), 0.7)
        s.snd['catch'] = s.mk(add(noise(0.03, 0.008, 0.8), tone(700, 0.03, 0.01)), 0.3)
        s.snd['stick'] = s.mk(add(noise(0.05, 0.01, 0.95), tone(900, 0.04, 0.01, 'sq')), 0.35)
        s.snd['drop'] = s.mk(add(noise(0.03, 0.006, 0.9), tone(1000, 0.03, 0.008)), 0.35)
        s.snd['blip'] = s.mk(tone(880, 0.06, 0.03, 'sq'), 0.25)
        s.snd['ok'] = s.mk(add(tone(660, 0.05, 0.04, 'sq'), [0.0] * int(0.05 * SR) + tone(990, 0.08, 0.05, 'sq')), 0.25)
        s.snd['whistle'] = s.mk(tone(2250, 0.55, 0.4, 'sin', 0.01, 0.025, 28), 0.45)
        horn = add(tone(155, 2.2, 1.6, 'saw', 0.05, 0.004), tone(196, 2.2, 1.6, 'saw', 0.05, 0.004), tone(233, 2.2, 1.6, 'saw', 0.05, 0.004))
        s.snd['horn'] = s.mk(horn, 0.35)
        n = int(3.2 * SR)
        cr = noise(3.2, 99, 0.12, 0.3)
        s.snd['crowd'] = s.mk([v * min(1, i / (0.4 * SR)) * min(1, (n - i) / (1.6 * SR)) * 2.2 for i, v in enumerate(cr)], 0.8)
        # « Charge ! » à l'orgue (sonnerie traditionnelle des arénas)
        sw_ = noise(0.22, 0.09, 0.35, 0.05)
        s.snd['swing'] = s.mk([v * math.sin(math.pi * i / len(sw_)) for i, v in enumerate(sw_)], 0.6)
        s.snd['slash'] = s.mk(add(noise(0.16, 0.04, 0.8), tone(95, 0.2, 0.06, 'tri')), 0.9)
        s.snd['zap'] = s.mk(add(tone(1200, 0.22, 0.08, 'sq', 0.002, 0.3, 45), noise(0.18, 0.05, 0.9)), 0.45)
        s.snd['ko'] = s.mk(add(tone(55, 0.5, 0.18, 'tri'), noise(0.4, 0.12, 0.2), tone(90, 0.3, 0.1, 'sq')), 0.9)
        s.snd['charge'] = s.mk(s.organ([(0, .16, 67), (.16, .16, 72), (.32, .16, 76), (.48, .3, 79), (.82, .14, 76), (.96, .6, 79)]), 0.45)
        s.snd['organ'] = s.mk(s.organ([(0, .2, 62), (.2, .2, 64), (.4, .2, 66), (.6, .2, 67), (.8, .2, 69), (1.0, .2, 71), (1.2, .5, 73), (1.7, .5, 74)]), 0.4)

    def organ(s, notes):
        SR = s.SR
        tot = int((max(a + b for a, b, _ in notes) + 0.15) * SR)
        o = [0.0] * tot
        for st, du, m in notes:
            f = 440 * 2 ** ((m - 69) / 12)
            i0 = int(st * SR)
            n = int(du * SR)
            for i in range(n + int(0.08 * SR)):
                if i0 + i >= tot: break
                t = i / SR
                e = min(1, i / 200) * (1 if i < n else max(0, 1 - (i - n) / (0.08 * SR)))
                trem = 1 + 0.12 * math.sin(2 * math.pi * 6.2 * t)
                v = math.sin(2 * math.pi * f * t) + 0.5 * math.sin(4 * math.pi * f * t) + 0.25 * math.sin(6 * math.pi * f * t) + 0.12 * math.sin(8 * math.pi * f * t)
                o[i0 + i] += v * e * trem * 0.45
        return o

    def build_music(s):
        """Thème du menu : chiptune d'aréna, 8 mesures en boucle."""
        if not s.ok: return
        SR = s.SR
        bpm = 132
        beat = 60 / bpm
        tot = int(32 * beat * SR)
        o = [0.0] * tot
        lead = [69, 0, 72, 0, 76, 0, 81, 0, 79, 0, 76, 0, 72, 0, 74, 0, 77, 0, 76, 0, 74, 0, 72, 0, 71, 0, 67, 0, 71, 0, 76, 0,
                69, 72, 76, 81, 79, 76, 72, 74, 77, 76, 74, 72, 74, 76, 77, 79, 81, 0, 79, 0, 77, 0, 76, 0, 74, 72, 71, 72, 69, 0, 0, 0]
        bass = [45, 45, 57, 45, 43, 43, 55, 43, 41, 41, 53, 41, 40, 40, 52, 40] * 2
        rnd = random.Random(3)

        def voice(seq, step, wave, vol, dec):
            for k, m in enumerate(seq):
                if not m: continue
                f = 440 * 2 ** ((m - 69) / 12)
                i0 = int(k * step * SR)
                n = int(step * SR)
                ph = 0.0
                for i in range(n):
                    if i0 + i >= tot: break
                    ph += f / SR
                    p = ph % 1.0
                    if wave == 'sq': v = 1.0 if p < 0.25 else -1.0
                    else: v = 4 * abs(p - 0.5) - 1
                    o[i0 + i] += v * vol * math.exp(-i / (dec * SR))

        voice(lead, beat / 2, 'sq', 0.16, 0.25)
        voice(bass, beat, 'tri', 0.35, 0.4)
        for k in range(64):   # batterie
            i0 = int(k * beat / 2 * SR)
            if k % 4 == 0:
                for i in range(int(0.12 * SR)):
                    if i0 + i < tot: o[i0 + i] += math.sin(2 * math.pi * (110 - i / 60) * i / SR) * 0.5 * math.exp(-i / (0.04 * SR))
            if k % 4 == 2:
                for i in range(int(0.12 * SR)):
                    if i0 + i < tot: o[i0 + i] += (rnd.random() * 2 - 1) * 0.3 * math.exp(-i / (0.03 * SR))
            for i in range(int(0.03 * SR)):
                if i0 + i < tot: o[i0 + i] += (rnd.random() * 2 - 1) * 0.06 * math.exp(-i / (0.006 * SR))
        s.music['menu'] = s.mk(o, 0.8)

    def play(s, k, vol=1.0):
        if s.ok and s.cfg['sfx'] and k in s.snd:
            ch = s.snd[k].play()
            if ch: ch.set_volume(vol)

    def play_music(s, k):
        if not s.ok: return
        if not s.cfg['music'] or k is None:
            s.mchan.stop()
            s.cur = None
            return
        if s.cur == k: return
        s.cur = k
        if k in s.music:
            s.mchan.play(s.music[k], loops=-1, fade_ms=400)
            s.mchan.set_volume(0.55)


# ============================================================== PIXEL ART
DIGITS = {'0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
          '3': ['111', '001', '011', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
          '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
          '9': ['111', '101', '111', '001', '111']}
SKIN = (236, 188, 150)
CAGE = (150, 150, 162)
BOOT = (30, 30, 36)
BLADE = (214, 220, 230)
HOLDER = (70, 70, 80)
OUTLINE = (16, 16, 26)
EYE = (34, 28, 30)
VISOR = (176, 200, 226)


def lighten(c, t=0.3): return mix(c, (255, 255, 255), t)


def make_kit(T, away):
    j, s2 = (T['c2'], T['c1']) if away else (T['c1'], T['c2'])
    lum = sum(j) / 3
    pants = shade(T['c1'], 0.45) if not away else shade(T['c1'], 0.5)
    return dict(j=j, j2=shade(j, 0.72), st=s2, h=T['c1'] if away else j, h2=shade(T['c1'] if away else j, 0.7),
                p=pants, g=shade(T['c1'], 0.6), num=s2 if abs(sum(s2) / 3 - lum) > 60 else (20, 20, 20) if lum > 140 else (245, 245, 245),
                accent=T['c3'], boots=T.get('boots', 'roller'), rat=T.get('rat', False),
                skin=(150, 124, 108) if T.get('rat') else SKIN)


def outline(surf):
    w, h = surf.get_size()
    o = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    m = pygame.mask.from_surface(surf)
    sil = m.to_surface(setcolor=OUTLINE + (255,), unsetcolor=(0, 0, 0, 0))
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        o.blit(sil, (dx, dy))
    o.blit(surf, (1, 1))
    return o


def painter(S):
    """Outils de dessin : coordonnées en unités de sprite (x Q pixels), F/Lf en pixels fins."""
    def R(x, y, w, h, c):
        pygame.draw.rect(S, c, (round(x * Q), round(y * Q), max(1, round(w * Q)), max(1, round(h * Q))))
    def E(x, y, w, h, c, wd=0):
        pygame.draw.ellipse(S, c, (round(x * Q), round(y * Q), max(2, round(w * Q)), max(2, round(h * Q))), wd)
    def F(x, y, w, h, c):
        pygame.draw.rect(S, c, (round(x * Q), round(y * Q), w, h))
    def L(x0, y0, x1, y1, c, w=1):
        pygame.draw.line(S, c, (round(x0 * Q), round(y0 * Q)), (round(x1 * Q), round(y1 * Q)), w)
    return R, E, F, L


def draw_number(S, txt, cx, y, c, k=2):
    """Numéro en chiffres 3x5 agrandis k fois ; cx, y en pixels fins."""
    w = len(txt) * 4 * k - k
    x0 = int(cx - w / 2)
    for i, ch in enumerate(txt):
        rows = DIGITS.get(ch)
        if not rows: continue
        for jj, row in enumerate(rows):
            for m_, b in enumerate(row):
                if b == '1': pygame.draw.rect(S, c, (x0 + i * 4 * k + m_ * k, y + jj * k, k, k))


def skate(R, F, L, x, w, fwd=0.0, boots='roller', E=None):
    R(x, 23, w, 2, BOOT)
    F(x + 0.34, 23.34, max(1, round(w * Q) - 2), 1, (88, 88, 100))
    L(x + 0.4, 24.0, x + w - 0.6, 23.6, (230, 230, 236))
    if boots == 'hover':      # hover-blade : semelle anti-grav lumineuse
        R(x - 0.5 + fwd, 25, w + 1.0, 0.5, (64, 68, 80))
        R(x - 0.3 + fwd, 25.5, w + 0.6, 0.5, (120, 240, 255))
    else:                     # roller : trois roues
        R(x - 0.3 + fwd, 24.9, w + 0.6, 0.3, HOLDER)
        for i in range(3):
            cx = x - 0.4 + fwd + i * (w + 0.8) / 3
            E(cx, 25.0, 1.1, 1.0, (36, 36, 40))
            F(cx + 0.35, 25.3, 1, 1, (150, 150, 160))


def sock(R, F, x, y, w, c, st):
    R(x, y, w, 23 - y, c)
    R(x, y + 1.2, w, 0.55, st)
    R(x, y + 2.1, w, 0.34, st)
    F(x, y, 1, round((23 - y) * Q), lighten(c, 0.22))


def skater_sprite(kit, d, frame, num=None):
    """d : 0 dos, 1 dos-diagonale droite, 2 profil droit, 3 face-diagonale droite, 4 face. frame : 0 repos, 1-2 enjambées."""
    S = pygame.Surface((15 * Q, 26 * Q), pygame.SRCALPHA)
    R, E, F, L = painter(S)
    j, j2, st, hc, h2, p, g = kit['j'], kit['j2'], kit['st'], kit['h'], kit['h2'], kit['p'], kit['g']
    jh, hh, gh = lighten(j, 0.28), lighten(hc, 0.4), lighten(g, 0.3)
    SK_ = kit.get('skin', SKIN)
    if d == 2:   # profil
        if frame == 0: legs = [(5, 19, 0), (7, 19, 1)]
        elif frame == 1: legs = [(8, 19, 0), (3, 19, 1)]
        else: legs = [(3, 19, 0), (8, 18, 1)]
        for lx, ly, back in sorted(legs, key=lambda t: -t[2]):
            sock(R, F, lx, ly, 3, j2 if back else j, shade(st, 0.8) if back else st)
            skate(R, F, L, lx, 3.6, 0.3, kit['boots'], E)
        R(4, 15, 6, 4, p)
        R(4, 15, 6, 0.67, shade(p, 0.7))
        R(4, 16, 0.4, 3, st)
        E(3.5, 6, 7.5, 4, j)
        R(4, 7.5, 7, 7.5, j)
        R(4, 7, 2, 8, j2)
        R(10.4, 8, 0.4, 6, jh)
        R(4, 12.6, 7, 0.67, st)
        R(4, 13.6, 7, 0.34, st)
        R(7, 8, 3, 4.4, j)                 # bras avant
        R(7, 10.6, 3, 0.5, st)
        E(8.8, 11.6, 3.4, 2.8, g)          # gant
        F(9.4, 12.0, 2, 2, gh)
        E(4, 0, 6.6, 5.8, hc)              # casque
        E(4.6, 0.5, 2.6, 1.6, hh)
        R(8.2, 2, 2.6, 3, SK_)            # visage
        F(10.8, 3.0, 2, 2, shade(SK_, 0.85))
        F(9.4, 2.7, 2, 2, EYE)
        R(8, 1.6, 3.1, 0.6, VISOR)
        L(10.9, 2.0, 10.9, 5.0, CAGE)
        L(8.4, 4.7, 10.9, 4.7, CAGE)
        L(6.4, 4.8, 8.6, 5.4, (40, 40, 46))   # jugulaire
    else:
        back = d in (0, 1)
        sh = 1 if d in (1, 3) else 0
        if frame == 0: lx, rx, ly, ry = 4, 8, 19, 19
        elif frame == 1: lx, rx, ly, ry = 3, 8, 19, 18
        else: lx, rx, ly, ry = 4, 9, 18, 19
        for x, y in ((lx, ly), (rx, ry)):
            sock(R, F, x, y, 3, j, st)
            skate(R, F, L, x, 3, 0.0, kit['boots'], E)
        R(4, 15, 7, 4, p)                  # culottes
        R(4, 15, 7, 0.67, shade(p, 0.7))
        L(7.5, 15.7, 7.5, 19, shade(p, 0.6))
        R(4, 15.7, 0.34, 3.3, st)
        R(10.66, 15.7, 0.34, 3.3, st)
        E(2, 6, 11, 4.4, j)                # épaules
        R(3, 7.5, 9, 7.5, j)
        R(1, 8, 2, 6, j)
        R(12, 8, 2, 6, j2)
        R(10, 6.8, 2, 8.2, j2)
        R(3, 7.5, 0.67, 7, jh)
        R(1, 8.4, 0.5, 5, jh)
        R(1, 11, 2, 0.67, st)
        R(12, 11, 2, 0.67, st)
        R(3, 13, 9, 0.67, st)
        R(3, 14, 9, 0.34, st)
        E(0.6, 13.5, 2.8, 2.6, g)          # gants
        E(11.6, 13.5, 2.8, 2.6, g)
        F(1.1, 13.9, 2, 2, gh)
        E(4 + sh, 0, 7, 6, hc)             # casque
        E(4.6 + sh, 0.5, 2.8, 1.8, hh)
        if back:
            L(6.3 + sh, 1.0, 6.3 + sh, 2.6, kit['h2'])
            L(8.7 + sh, 1.0, 8.7 + sh, 2.6, kit['h2'])
            if num is not None:
                draw_number(S, str(num), (7.5 + sh) * Q, round(7.9 * Q), kit['num'], k=2)
            if sh: R(10.6 + sh, 2.2, 0.6, 1.6, SK_)
        else:
            E(5 + sh, 1.8, 5, 3.9, SK_)
            R(5 + sh, 1.8, 5, 0.6, VISOR)
            F(6.2 + sh, 3.0, 2, 2, EYE)
            F(8.2 + sh, 3.0, 2, 2, EYE)
            F(7.2 + sh, 4.4, 2, 1, shade(SK_, 0.7))
            for yy in (3.9, 4.8):
                L(5.2 + sh, yy, 9.8 + sh, yy, CAGE)
            for xx in (6.0, 7.5, 9.0):
                L(xx + sh, 2.6, xx + sh, 5.4, CAGE)
            E(6 + sh, 8, 3, 3, st)          # écusson
            E(6.7 + sh, 8.7, 1.6, 1.6, kit['accent'])
    if kit.get('rat'):             # Ratfolk : oreilles par-dessus le casque, museau rose
        sh_ = 1 if d in (1, 3) else 0
        ears = [(3.6 + sh_, -0.4), (9.2 + sh_, -0.4)] if d != 2 else [(4.6, -0.6)]
        for ex, ey in ears:
            E(ex, ey, 2.2, 2.4, (150, 124, 108))
            E(ex + 0.5, ey + 0.5, 1.2, 1.4, (226, 150, 160))
        if d in (3, 4): F(7.2 + sh_, 4.6, 3, 2, (226, 120, 140))
        elif d == 2: F(11.2, 3.4, 2, 2, (226, 120, 140))
    return outline(S)


def goalie_sprite(kit, d, frame):
    S = pygame.Surface((19 * Q, 26 * Q), pygame.SRCALPHA)
    R, E, F, L = painter(S)
    j, j2, st = kit['j'], kit['j2'], kit['st']
    PAD, PAD2 = (240, 240, 244), (196, 198, 210)
    sp = 1 if frame == 1 else 0
    for x in (2 - sp, 11 + sp):                      # jambières
        R(x, 14, 6, 11, PAD)
        R(x + 4, 14, 2, 11, PAD2)
        for yy in (17, 21):
            R(x, yy, 6, 0.67, j)
        for yy in (15.3, 19.3, 23.3):
            L(x + 0.4, yy, x + 5.6, yy, PAD2)
        R(x, 25, 6, 1, BOOT)
    R(4, 12, 11, 3, kit['p'])
    R(3, 5, 13, 8, j)
    R(13, 5, 3, 8, j2)
    R(3, 5, 0.67, 8, lighten(j, 0.28))
    R(1, 6, 3, 6, j)
    R(15, 6, 3, 6, j2)
    R(3, 10, 13, 0.67, st)
    R(3, 11, 13, 0.34, st)
    if d == 2:
        R(13, 7, 6, 5, PAD)                          # bouclier
        R(14, 8, 4, 3, j)
        E(4, 0, 7, 6, (236, 236, 236))
        R(9, 1, 3, 4, (60, 60, 70))
        for yy in (2, 3, 4):
            L(9, yy, 12, yy, CAGE)
        R(4, 1, 2, 3, st)
    else:
        if d >= 3:                                   # mitaine
            E(0, 4, 5, 6, (230, 200, 60))
            for xx in (1.2, 2.4, 3.6):
                L(xx, 4.8, xx, 8.6, (180, 150, 40))
        else:
            E(0, 4, 5, 6, PAD)
        R(1, 5, 3, 4, shade(st, 0.9)) if d < 3 else None
        R(14, 6, 5, 6, PAD)                          # bouclier
        R(15, 7, 3, 4, j)
        E(6, 0, 7, 6.2, (236, 236, 236))             # masque
        R(6.4, 0.3, 6.2, 0.8, kit['h'])
        if d >= 3:
            R(7, 2, 5, 3, (60, 60, 70))
            for yy in (2.8, 3.8):
                L(7, yy, 12, yy, CAGE)
            for xx in (8.2, 9.5, 10.8):
                L(xx, 2, xx, 5, CAGE)
            R(6.2, 1.2, 0.8, 3.6, st)
            R(12, 1.2, 0.8, 3.6, st)
        else:
            R(8, 1, 3, 4, kit['h'])
            L(9.5, 0.6, 9.5, 5.2, st, 2)
    return outline(S)


def build_rink(logo_team=None, side=True):
    """Arène du Sous-Monde : plancher de plaques d'acier rouillées, lignes peintes usées, gradins de la ruche."""
    k = TQ
    rnd = random.Random(42)
    tex = pygame.Surface((TW * k, TH * k))
    tex.fill((18, 17, 20))
    # gradins : la faune de la ruche (haillons, masques à gaz, lunettes qui brillent, couleurs des maisons)
    skins = [(236, 188, 150), (198, 146, 108), (140, 96, 66), (250, 214, 180), (112, 76, 54), (150, 124, 108)]
    rags = [(70, 60, 50), (54, 50, 46), (90, 70, 52), (60, 64, 58), (110, 40, 36), (40, 44, 60), (84, 80, 70), (46, 40, 36)]
    houses = [T['c1'] for T in TEAMS]
    hairs = [(40, 30, 24), (90, 60, 36), (20, 20, 22), (150, 150, 150), None, None, None]
    tile = pygame.Surface((320, 200))
    tile.fill((20, 19, 24))
    for y in range(0, 200, 10):
        pygame.draw.line(tile, (34, 30, 32), (0, y + 9), (320, y + 9), 2)
        for x in range(0, 320, 8):
            if rnd.random() < 0.8:
                c = rnd.choice(houses) if rnd.random() < 0.22 else rnd.choice(rags)
                ox = rnd.choice((0, 0, 1, -1))
                pygame.draw.rect(tile, shade(c, 0.78), (x + ox + 1, y + 5, 6, 4))
                pygame.draw.rect(tile, c, (x + ox + 2, y + 5, 4, 2))
                r = rnd.random()
                if r < 0.12:                                   # masque à gaz
                    pygame.draw.rect(tile, (70, 74, 70), (x + ox + 2, y + 1, 4, 4))
                    tile.set_at((x + ox + 3, y + 4), (30, 30, 30))
                else:
                    sk = rnd.choice(skins)
                    pygame.draw.rect(tile, sk, (x + ox + 2, y + 1, 4, 4))
                    hr = rnd.choice(hairs)
                    if hr: pygame.draw.rect(tile, hr, (x + ox + 2, y + 1, 4, 1))
                if r > 0.93:                                   # lunettes qui brillent dans le noir
                    gl = rnd.choice(((120, 255, 120), (255, 80, 60), (120, 220, 255)))
                    tile.set_at((x + ox + 2, y + 2), gl)
                    tile.set_at((x + ox + 5, y + 2), gl)
                if rnd.random() < 0.08:
                    sk = rnd.choice(skins)
                    pygame.draw.rect(tile, sk, (x + ox + 1, y - 2, 1, 3))
                    pygame.draw.rect(tile, sk, (x + ox + 6, y - 2, 1, 3))
            elif rnd.random() < 0.05:                          # brasero
                pygame.draw.rect(tile, (60, 50, 40), (x + 2, y + 4, 4, 5))
                pygame.draw.rect(tile, (255, 150, 40), (x + 2, y + 1, 4, 3))
                tile.set_at((x + 3, y), (255, 230, 120))
    W_, H_ = TW * k, TH * k
    x0, x1, y0, y1 = (PX - 16) * k, (PX + RW + 16) * k, (PY - 16) * k, (PY + RL + 16) * k
    for rect, ang in (((0, 0, W_, y0), 0), ((0, y1, W_, H_ - y1), 180), ((x1, y0, W_ - x1, y1 - y0), -90), ((0, y0, x0, y1 - y0), 90)):
        t = pygame.transform.rotate(tile, -90 if side else ang)
        tex.set_clip(rect)
        for y in range(rect[1], rect[1] + rect[3], t.get_height()):
            for x in range(rect[0], rect[0] + rect[2], t.get_width()):
                tex.blit(t, (x, y))
    tex.set_clip(None)
    W = lambda v: int(round(v * k))
    P = lambda x, y: (W(x), W(y))
    # passerelle en caillebotis autour de l'arène + bancs
    pygame.draw.rect(tex, (40, 38, 40), (W(PX - 14), W(PY - 14), W(RW + 28), W(RL + 28)), border_radius=W(CR + 12))
    for yy in range(W(PY - 14), W(PY + RL + 14), 4):
        pygame.draw.line(tex, (30, 28, 30), (W(PX - 14), yy), (W(PX + RW + 14), yy))
    for y0_ in (PY + 140, PY + 212):
        pygame.draw.rect(tex, (60, 56, 52), (W(PX + RW + 2), W(y0_), W(10), W(48)))
        pygame.draw.rect(tex, (96, 70, 46), (W(PX + RW + 5), W(y0_ + 2), W(5), W(44)))
        for yy in range(y0_ + 4, y0_ + 46, 4):
            pygame.draw.rect(tex, (50, 50, 56), (W(PX + RW + 6), W(yy), W(3), W(2)))
    # plancher : plaques d'acier
    fl = pygame.Surface((W(RW), W(RL)), pygame.SRCALPHA)
    fl.fill((84, 84, 88, 255))
    PL = 20
    for py_ in range(0, RL, PL):
        for px_ in range(0, RW, PL):
            c = shade((84, 84, 88), rnd.uniform(0.9, 1.08))
            c = mix(c, (96, 76, 60), rnd.uniform(0, 0.25))
            pygame.draw.rect(fl, c, (W(px_), W(py_), W(PL), W(PL)))
            pygame.draw.rect(fl, (52, 52, 58), (W(px_), W(py_), W(PL), W(PL)), 2)
            pygame.draw.line(fl, shade(c, 1.18), (W(px_) + 2, W(py_) + 2), (W(px_ + PL) - 3, W(py_) + 2))
            for rx, ry in ((2, 2), (PL - 2, 2), (2, PL - 2), (PL - 2, PL - 2)):
                pygame.draw.rect(fl, (126, 124, 122), (W(px_ + rx) - 1, W(py_ + ry) - 1, 2, 2))
                fl.set_at((W(px_ + rx), W(py_ + ry)), (40, 40, 44))
    stains = pygame.Surface((W(RW), W(RL)), pygame.SRCALPHA)
    for _ in range(70):                                      # rouille
        x, y = rnd.randrange(W(RW)), rnd.randrange(W(RL))
        r = rnd.randint(6, 26)
        pygame.draw.ellipse(stains, (128, 62, 30, rnd.randint(30, 70)), (x - r, y - r * 0.7, 2 * r, 1.4 * r))
    for _ in range(25):                                      # huile
        x, y = rnd.randrange(W(RW)), rnd.randrange(W(RL))
        r = rnd.randint(5, 16)
        pygame.draw.ellipse(stains, (24, 24, 30, rnd.randint(50, 90)), (x - r, y - r * 0.6, 2 * r, 1.2 * r))
    fl.blit(stains, (0, 0))
    for _ in range(200):                                     # éraflures de roues et de lames
        x, y = rnd.randrange(W(RW)), rnd.randrange(W(RL))
        a = rnd.uniform(0, math.pi)
        Ln = rnd.uniform(8, 40)
        pygame.draw.line(fl, (112, 112, 116), (x, y), (x + math.cos(a) * Ln, y + math.sin(a) * Ln))
    # peinture (usée par endroits)
    paint = pygame.Surface((W(RW), W(RL)), pygame.SRCALPHA)
    RED, YEL, WHT = (178, 52, 38), (226, 186, 36), (206, 204, 190)
    if logo_team is not None:
        T = TEAMS[logo_team]
        f = pygame.font.Font(None, 30 * k)
        lg = f.render(T['ab'], True, mix(T['c1'], (84, 84, 88), 0.35))
        paint.blit(lg, (W(CX) - lg.get_width() / 2, W(RL / 2) - lg.get_height() / 2))
    for e in (0, 1):
        gy = goal_y(e)
        ii = into(e)
        pts = [P(CX + math.cos(a) * 12, gy + ii * math.sin(a) * 12) for a in [kk * math.pi / 32 for kk in range(33)]]
        cr = pygame.Surface((W(RW), W(RL)), pygame.SRCALPHA)        # enclave : bandes de danger jaunes et noires
        for xx in range(-W(RL), W(RW) + W(RL), 12):
            pygame.draw.line(cr, YEL, (xx, 0), (xx + W(RL), W(RL)), 6)
        m = pygame.Surface((W(RW), W(RL)), pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), pts)
        cr.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        pygame.draw.polygon(paint, (30, 28, 26, 255), pts)
        paint.blit(cr, (0, 0))
        pygame.draw.lines(paint, RED, False, pts, 2)
        yb = 0 if e == 0 else RL - 0.5
        pygame.draw.line(paint, RED, P(CX - 11, gy), P(CX - 15, yb), 2)
        pygame.draw.line(paint, RED, P(CX + 11, gy), P(CX + 15, yb), 2)
        pygame.draw.line(paint, RED, P(0, gy), P(RW, gy), 2)
    for by in (BL_TOP, BL_BOT):
        pygame.draw.rect(paint, YEL, (0, W(by - 1), W(RW), W(2)))
        for xx in range(0, RW, 8):
            pygame.draw.rect(paint, (30, 28, 26), (W(xx), W(by - 1), W(2), W(2)))
    pygame.draw.rect(paint, RED, (0, W(RL / 2 - 1), W(RW), W(2)))
    pygame.draw.circle(paint, WHT, P(CX, RL / 2), W(30), 2)
    pygame.draw.circle(paint, RED, P(CX, RL / 2), W(1.5))
    for (x, y) in FO_DOTS:
        pygame.draw.circle(paint, WHT, P(x, y), W(30), 2)
        pygame.draw.circle(paint, RED, P(x, y), W(3))
        for sx in (-1, 1):
            for sy in (-1, 1):
                pygame.draw.line(paint, WHT, P(x + sx * 29.5, y + sy * 3), P(x + sx * 33, y + sy * 3), 2)
                pygame.draw.line(paint, WHT, P(x + sx * 4, y + sy * 6), P(x + sx * 4, y + sy * 10), 2)
                pygame.draw.line(paint, WHT, P(x + sx * 4, y + sy * 6), P(x + sx * 8, y + sy * 6), 2)
    for (x, y) in ((CX - 44, 162), (CX + 44, 162), (CX - 44, 238), (CX + 44, 238)):
        pygame.draw.circle(paint, RED, P(x, y), W(3))
    f2 = pygame.font.Font(None, 9 * k)
    for txt, yy in (('LIGUE DU SOUS-MONDE', RL / 2 - 46), ('LIGUE DU SOUS-MONDE', RL / 2 + 46)):
        im = f2.render(txt, True, (150, 146, 136))
        paint.blit(im, (W(CX) - im.get_width() / 2, W(yy) - im.get_height() / 2))
    for _ in range(1600):                                    # usure de la peinture
        x, y = rnd.randrange(W(RW)), rnd.randrange(W(RL))
        paint.fill((0, 0, 0, 0), (x, y, rnd.randint(1, 4), rnd.randint(1, 3)))
    fl.blit(paint, (0, 0))
    m = pygame.Surface((W(RW), W(RL)), pygame.SRCALPHA)
    pygame.draw.rect(m, (255, 255, 255, 255), (0, 0, W(RW), W(RL)), border_radius=W(CR))
    fl.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    tex.blit(fl, P(PX, PY))
    tex.set_at((0, 0), (18, 17, 20))
    return tex


def build_perimeter(step=5.0):
    pts = []

    def line(x0, y0, x1, y1, nx, ny, kind):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, nx, ny, kind))

    def arc(cx, cy, a0, a1):
        n = max(2, int(CR * abs(a1 - a0) / step))
        for i in range(n):
            a = a0 + (a1 - a0) * i / n
            pts.append((cx + math.cos(a) * CR, cy + math.sin(a) * CR, math.cos(a), math.sin(a), 'c'))

    line(CR, 0, RW - CR, 0, 0, -1, 'end')
    arc(RW - CR, CR, -math.pi / 2, 0)
    line(RW, CR, RW, RL - CR, 1, 0, 'side')
    arc(RW - CR, RL - CR, 0, math.pi / 2)
    line(RW - CR, RL, CR, RL, 0, 1, 'end')
    arc(CR, RL - CR, math.pi / 2, math.pi)
    line(0, RL - CR, 0, CR, -1, 0, 'side')
    arc(CR, CR, math.pi, 1.5 * math.pi)
    segs = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        nx, ny, _ = norm(a[2] + b[2], a[3] + b[3])
        segs.append((a[0], a[1], b[0], b[1], nx, ny))
    return segs


# ============================================================== VUE (projection)
class View:
    def __init__(s, yaw, tx, ty, sw, zoom=1.0):
        """zoom > 1 : la caméra se rapproche (tout est plus gros) ; la cible reste à la rangée TROW."""
        s.yaw = yaw
        s.fx, s.fy = math.sin(yaw), -math.cos(yaw)
        s.rx, s.ry = math.cos(yaw), math.sin(yaw)
        s.px, s.py = tx - s.fx * D0, ty - s.fy * D0
        s.sw = sw
        s.cx = sw / 2
        s.zoom = zoom
        s.hy, s.fs, s.kk = TROW - (TROW - HY) * zoom, FS * zoom, KK * zoom
        s.bands = bands_for(zoom)

    def proj(s, x, y):
        dx, dy = x - s.px, y - s.py
        fw = dx * s.fx + dy * s.fy
        if fw < 60: return None
        sc = s.fs / fw
        return s.cx + (dx * s.rx + dy * s.ry) * sc, s.hy + s.kk / fw, sc, fw

    def unproj(s, sx, sy):
        """Point de l'écran -> point sur la glace."""
        if sy <= s.hy + 1: return None
        fw = s.kk / (sy - s.hy)
        lat = (sx - s.cx) * fw / s.fs
        return s.px + s.fx * fw + s.rx * lat, s.py + s.fy * fw + s.ry * lat

    def screen_dir(s, ang):
        """Index 0..7 (0 = vers le haut de l'écran) d'une direction monde."""
        vx, vy = math.cos(ang), math.sin(ang)
        sx = vx * s.rx + vy * s.ry
        sy = -(vx * s.fx + vy * s.fy)
        return int(round(math.atan2(sx, -sy) / (math.pi / 4))) % 8, sx, sy


_BANDS = {}


def bands_for(zoom):
    """Bandes de rendu du sol (rangée, hauteur, profondeur haut/bas, échelle) pour un zoom donné."""
    out = _BANDS.get(zoom)
    if out is None:
        hy, kk, fs = TROW - (TROW - HY) * zoom, KK * zoom, FS * zoom
        out = []
        for a in range(0, SH, BAND):
            n = min(BAND, SH - a)
            out.append((a, n, kk / (a - hy), kk / (a + n - hy), fs / (kk / (a + n / 2 - hy))))
        _BANDS[zoom] = out
    return out


# ============================================================== MANETTES
class Pad:
    def __init__(s):
        s.x = s.y = 0.0
        s.a = s.b = s.c = s.d = s.st = False
        s.ea = s.eb = s.ebu = s.ec = s.ed = s.est = False   # fronts mémorisés jusqu'à consommation

    def set(s, x, y, a, b, st, c=False, d=False):
        if c and not s.c: s.ec = True
        if d and not s.d: s.ed = True
        s.c = c
        s.d = d
        if a and not s.a: s.ea = True
        if b and not s.b: s.eb = True
        if s.b and not b: s.ebu = True
        if st and not s.st: s.est = True
        s.x, s.y, s.a, s.b, s.st = x, y, a, b, st

    def consume(s):
        s.ea = s.eb = s.ebu = s.ec = s.ed = s.est = False


# ============================================================== JOUEURS / RONDELLE
class Player:
    def __init__(s, team, idx, role, num, name, spd):
        s.team, s.idx, s.role, s.num, s.name = team, idx, role, num, name
        s.goalie = role == 'G'
        s.r = GR if s.goalie else PR
        s.x = s.y = 0.0
        s.vx = s.vy = 0.0
        s.face = 0.0
        s.spd = spd
        s.stun = s.check_t = s.check_cd = s.nopick = 0.0
        s.poke_t = s.poke_cd = 0.0
        s.fmode = 0
        s.manual_t = 0.0
        s.hunt = None
        s.hunt_t = 0.0
        s.poke_hit = False
        s.pdx = s.pdy = 0.0
        s.anim = 0.0
        s.charge = -1.0
        s.recv_t = 9.0
        s.g = s.a = s.hits = s.saves = s.shots = 0
        s.acc, s.vmax, s.glide, s.hover, s.size = 1.0, 1.0, 95, False, 1.0
        s.maxhp = s.hp = 10
        s.weapon = None
        s.strike_t = s.strike_cd = 0.0
        s.struck = False
        s.sdx = s.sdy = 0.0
        s.ko_t = s.out_t = s.poison = 0.0
        s.out = False
        s.kos = s.wounds = 0
        s.hunt_strike = False


class Puck:
    def __init__(s):
        s.x, s.y, s.z = CX, RL / 2, 0.0
        s.vx = s.vy = s.vz = 0.0
        s.owner = s.last = s.pass_to = None
        s.shot = None
        s.in_net = None
        s.rolled = set()
        s.chain = []


# ============================================================== MATCH
class Match:
    def __init__(s, app, home, away, humans, plen, diff, demo=False):
        s.app = app
        s.cfg = app.cfg
        s.ti = [home, away]
        s.humans = humans          # [index de manette ou None] par équipe
        s.diff = diff
        s.demo = demo
        s.kits = [make_kit(TEAMS[home], False), make_kit(TEAMS[away], True)]
        s.pl = []
        s.team = [[], []]
        for t in (0, 1):
            T = TEAMS[s.ti[t]]
            lo = default_loadout(s.ti[t])
            if humans[t] is not None:
                saved = app.cfg.get('loadout', {}).get(T['key'])
                if saved and len(saved) == 5 and all(w in WEAPONS for w in saved): lo = list(saved)
            for i, (role, num, name, spd) in enumerate(team_roster(s.ti[t])):
                p = Player(t, i, role, num, name, spd)
                hover = T['boots'] == 'hover'
                p.acc, p.vmax, p.glide = (0.82, 1.07, 55) if hover else (1.08, 0.97, 120)
                p.hover = hover
                p.size = T['size']
                p.maxhp = p.hp = 99 if p.goalie else round(14 * T['tough'])
                p.weapon = None if p.goalie else lo[i]
                s.pl.append(p)
                s.team[t].append(p)
        s.goalies = [s.team[0][5], s.team[1][5]]
        s.skaters = [p for p in s.pl if not p.goalie]
        s.puck = Puck()
        s.period = 1
        s.plen = plen * 60
        s.clock = s.plen
        s.score = [0, 0]
        s.sog = [0, 0]
        s.hitc = [0, 0]
        s.koc = [0, 0]
        s.parts = []        # éclaboussures (x, y, z, vx, vy, vz, vie)
        s.fx = []           # effets : [type, x, y, z, vx, vy, vz, vie, vie max, couleur, taille, texte, réf]
        s.trail = []        # traînée de la rondelle
        s.vent_t = 0.0
        s.slow = 0.0        # ralenti (secondes réelles)
        s.zk = 0.0          # coup de zoom
        s.decals = []       # taches au sol
        s.ko_name = None
        s.attack_end = [0, 1]      # équipe 0 attaque le filet du haut en 1re période
        s.ctrl = [None, None]
        s.chaser = [None, None]
        s.latch = [None, None]
        s.state = 'faceoff'
        s.st = 0.0
        s.time = 0.0
        s.msg = None
        s.msg_t = 0.0
        s.sub = None
        s.shake = 0.0
        s.last_save = -9.0
        s.fo_spot = (CX, RL / 2)
        s.fo_press = [False, False]
        s.goal_info = None
        s.cam_tgt = s.cam_yaw = math.pi / 2 if s.cfg['cam'] == 'side' else 0.0
        s.cam_x, s.cam_y = (52.0 if s.cfg['cam'] == 'side' else CX), RL / 2
        s.view = None
        s.sw_t = 0.0
        s.result = None
        s.faceoff(CX, RL / 2)

    # ---------------------------------------------------------- aides géométriques
    def own_end(s, t): return 1 - s.attack_end[t]
    def u(s, t, y):
        o = s.own_end(t)
        return (y - goal_y(o)) * into(o)
    def wy(s, t, u):
        o = s.own_end(t)
        return goal_y(o) + u * into(o)
    def wx(s, t, lane):
        return CX + lane * (1 if s.own_end(t) == 1 else -1)
    def is_cpu(s, t): return s.humans[t] is None
    def dfac(s, t, key):
        if s.is_cpu(t) and not s.is_cpu(1 - t): return DIFF[key][s.diff]
        if key == 'goalie' and not s.is_cpu(t) and s.is_cpu(1 - t): return DIFF['hgoalie'][s.diff]
        return DIFF[key][1]
    def pad_of(s, t):
        k = s.humans[t]
        return None if k is None else s.app.pads[k]
    def maxspd(s, p):
        if p.goalie: return 62 * TEAMS[s.ti[p.team]]['gk']
        v = 86 * p.spd * p.vmax * s.dfac(p.team, 'speed')
        if p.poison > 0: v *= 0.72
        if s.puck.owner is p: v *= 0.92
        if p.charge >= 0: v *= 0.62
        return v

    # ---------------------------------------------------------- mises au jeu
    def faceoff(s, dx, dy):
        pk = s.puck
        pk.x, pk.y, pk.z = dx, dy, 0.0
        pk.vx = pk.vy = pk.vz = 0.0
        pk.owner = pk.pass_to = pk.shot = pk.in_net = None
        pk.rolled = set()
        pk.chain = []
        for t in (0, 1):
            own = s.own_end(t)
            sg = -into(own)          # du point vers le filet de l'équipe
            lat = 1 if own == 1 else -1
            for p in s.team[t]:
                if p.ko_t > 0: s.to_bench(p)
                if p.out: continue
                p.vx = p.vy = 0.0
                p.stun = p.check_t = 0.0
                p.strike_t = 0.0
                p.charge = -1.0
                p.nopick = 0.0
                if p.goalie:
                    p.x, p.y = CX, goal_y(own) + into(own) * 5
                else:
                    off = {'C': (0, 9), 'LW': (-28, 16), 'RW': (28, 16), 'LD': (-22, 44), 'RD': (22, 44)}[p.role]
                    x = dx + off[0] * lat
                    y = dy - sg * 0 + sg * off[1]
                    if p.role != 'C': x = clamp(x, 12, RW - 12)
                    x, y, _, _, _ = rink_clamp(x, y, 7)
                    p.x, p.y = x, y
                p.face = math.atan2(-sg, 0) if not p.goalie else math.atan2(into(own), 0)
            if s.humans[t] is not None:
                c = s.team[t][0]
                s.ctrl[t] = c if not c.out else s.nearest(t, dx, dy)
        s.state = 'faceoff'
        s.st = 0.0
        s.fo_press = [False, False]
        s.dropped = False

    def upd_faceoff(s, dt):
        pk = s.puck
        for p in s.pl:
            if not p.out: p.vx = p.vy = 0.0
        if s.st >= 0.9 and not s.dropped:
            s.dropped = True
            pk.z = 9.0
            pk.vz = 0.0
            s.app.audio.play('drop')
        if s.dropped:
            pk.vz -= 220 * dt
            pk.z = max(0.0, pk.z + pk.vz * dt)
            for t in (0, 1):
                pd = s.pad_of(t)
                if pd and (pd.ea or pd.eb): s.fo_press[t] = True
                if s.assist(t) and s.app.gestures:
                    s.fo_press[t] = True
                    s.app.gestures.clear()
        if s.st >= 1.25:
            p0 = s.dfac(0, 'faceoff') if s.is_cpu(0) else 1 - s.dfac(1, 'faceoff') if s.is_cpu(1) else 0.5
            if s.fo_press[0] and not s.fo_press[1]: p0 += 0.28
            if s.fo_press[1] and not s.fo_press[0]: p0 -= 0.28
            w = 0 if random.random() < p0 else 1
            c = s.team[w][0] if not s.team[w][0].out else (s.nearest(w, pk.x, pk.y) or s.team[w][0])
            sg = -into(s.own_end(w))
            dx, dy, _ = norm(random.uniform(-0.6, 0.6), sg)
            pk.vx, pk.vy, pk.z = dx * 95, dy * 95, 0.0
            pk.last = c
            pk.chain = [c]
            for t in (0, 1): s.team[t][0].nopick = 0.3
            s.sparks(pk.x, pk.y, 1, 8, (255, 220, 140), 60)
            s.ring(pk.x, pk.y, (255, 240, 200), 8, 0.3)
            s.state = 'play'
            s.st = 0.0
            s.app.audio.play('stick')

    # ---------------------------------------------------------- boucle
    def step(s, dt):
        s.time += dt
        s.update_bench(dt)
        s.update_parts(dt)
        s.update_fx(dt)
        s.msg_t = max(0.0, s.msg_t - dt)
        s.shake = max(0.0, s.shake - dt * 14)
        s.st += dt
        st = s.state
        if st == 'faceoff': s.upd_faceoff(dt)
        elif st == 'play': s.upd_play(dt)
        else:
            s.upd_dead(dt)
            if st == 'goal' and s.st > 3.4: s.after_goal()
            elif st == 'stop' and s.st > 1.5: s.faceoff(*s.fo_spot)
        s.update_cam(dt)
        for t in (0, 1):
            pd = s.pad_of(t)
            if pd: pd.consume()

    # ---------------------------------------------------------- violence : coups d'arme, K.-O., banc
    def start_strike(s, p, dx=0.0, dy=0.0):
        """Coup d'arme vers (dx, dy) ; vise tout seul l'adversaire le plus proche devant, à portée."""
        if p.goalie or p.weapon is None or p.strike_cd > 0 or p.stun > 0 or p.out or s.puck.owner is p: return False
        W = WEAPONS[p.weapon]
        has = abs(dx) + abs(dy) > 0.1
        best, bd = None, 1e9
        for q in s.team[1 - p.team]:
            if q.out or q.ko_t > 0: continue
            ex, ey = q.x - p.x, q.y - p.y
            d = math.hypot(ex, ey)
            if d > W['reach'] + 14: continue
            if has and d > 1 and (ex * dx + ey * dy) / (d * math.hypot(dx, dy)) < 0.2: continue
            if d < bd: best, bd = q, d
        if best is not None: dx, dy = best.x - p.x, best.y - p.y
        dx, dy, _ = norm(dx, dy)
        if dx == 0 and dy == 0: dx, dy = math.cos(p.face), math.sin(p.face)
        p.face = math.atan2(dy, dx)
        p.sdx, p.sdy = dx, dy
        p.strike_t = 0.26
        p.strike_cd = W['cd']
        p.struck = False
        p.charge = -1.0
        p.vx += dx * 30
        p.vy += dy * 30
        s.app.audio.play('swing', 0.7)
        return True

    def update_strike(s, p, dt):
        p.strike_t -= dt
        if p.struck or p.strike_t > 0.14 or p.weapon is None: return
        p.struck = True
        W = WEAPONS[p.weapon]
        best, bd = None, 1e9
        for q in s.pl:
            if q.team == p.team or q.out or q.ko_t > 0: continue
            ex, ey = q.x - p.x, q.y - p.y
            d = math.hypot(ex, ey)
            if d > W['reach'] + q.r: continue
            if d > 2 and (ex * p.sdx + ey * p.sdy) / d < 0.3: continue
            if d < bd: best, bd = q, d
        if best is not None: s.wound(p, best, W)

    def wound(s, p, q, W):
        nx, ny, _ = norm(q.x - p.x, q.y - p.y)
        if nx == 0 and ny == 0: nx, ny = p.sdx, p.sdy
        if s.puck.owner is q:
            s.loose(q, nx * 75 + random.uniform(-30, 30), ny * 75 + random.uniform(-30, 30))
        s.blood(q.x, q.y, nx, ny, 5 + W['dmg'][1])
        s.app.audio.play('zap' if W.get('shock') else 'slash')
        if q.goalie:                      # le gardien encaisse mais ne tombe pas hors de combat
            q.stun = max(q.stun, 0.5)
            q.vx, q.vy = nx * 40, ny * 40
            return
        dmg = random.randint(*W['dmg']) / TEAMS[s.ti[q.team]]['armor']
        q.hp -= dmg
        s.float_text(q.x, q.y, '-%d' % max(1, round(dmg)), (255, 70, 60))
        s.sparks(q.x, q.y, 8, 6, W['col'], 80, nx, ny, 0.9)
        if W.get('shock'): s.fx_add('bolt', q.x, q.y, life=W['stun'], ref=q)
        if W.get('glow'): s.ring(q.x, q.y, W['col'], 10, 0.3)
        q.wounds += 1
        q.vx, q.vy = nx * W['kb'], ny * W['kb']
        q.stun = max(q.stun, W['stun'])
        q.charge = -1.0
        q.check_t = q.strike_t = 0.0
        if W.get('poison'): q.poison = max(q.poison, W['poison'])
        s.shake = max(s.shake, 2.0 + W['dmg'][1] * 0.35)
        if q.hp <= 0: s.knockout(p, q)

    def knockout(s, p, q):
        q.hp = 0
        q.ko_t = 2.6
        q.stun = 2.7
        p.kos += 1
        s.koc[p.team] += 1
        s.ko_name = q
        s.flash('ko', 2.2)
        s.blood(q.x, q.y, 0, 0, 22)
        s.app.audio.play('ko')
        s.slow = 0.8
        s.zk = 0.16
        s.ring(q.x, q.y, (220, 30, 30), 22, 0.6)
        s.fx_add('skull', q.x, q.y, 14, 0, 0, 16, 1.6)
        s.app.audio.play('crowd', 0.6)
        if s.ctrl[q.team] is q:
            s.ctrl[q.team] = s.nearest(q.team, q.x, q.y, exclude=q) or q

    def to_bench(s, q):
        q.ko_t = 0.0
        q.out = True
        q.out_t = 20.0
        q.x, q.y = -9999.0, -9999.0
        q.vx = q.vy = 0.0
        q.strike_t = q.check_t = q.poke_t = 0.0
        q.hunt = None
        if s.ctrl[q.team] is q:
            s.ctrl[q.team] = s.nearest(q.team, s.puck.x, s.puck.y, exclude=q)

    def update_bench(s, dt):
        for q in s.pl:
            if q.ko_t > 0:
                q.ko_t -= dt
                q.stun = max(q.stun, 0.2)
                if q.ko_t <= 0: s.to_bench(q)
            elif q.out and s.state == 'play':
                q.out_t -= dt
                if q.out_t <= 0:            # un remplaçant saute par-dessus la bande, côté banc
                    q.out = False
                    q.hp = q.maxhp
                    q.poison = 0.0
                    q.stun = 0.0
                    q.x = RW - 8
                    q.y = RL / 2 + (36 if s.own_end(q.team) == 1 else -36)
                    q.vx, q.vy = -70.0, 0.0
                    q.face = math.pi
                    q.nopick = 0.3
                    s.sub = (q, 2.0)
            if q.poison > 0: q.poison -= dt
            if q.strike_cd > 0: q.strike_cd -= dt
        if s.sub is not None:
            q, t_ = s.sub
            s.sub = (q, t_ - dt) if t_ - dt > 0 else None
        if s.ctrl[0] is None or (s.ctrl[0] is not None and s.ctrl[0].out):
            if s.humans[0] is not None: s.ctrl[0] = s.nearest(0, s.puck.x, s.puck.y)
        if s.ctrl[1] is None or (s.ctrl[1] is not None and s.ctrl[1].out):
            if s.humans[1] is not None: s.ctrl[1] = s.nearest(1, s.puck.x, s.puck.y)

    # ---------------------------------------------------------- effets
    def fx_add(s, k, x, y, z=0.0, vx=0.0, vy=0.0, vz=0.0, life=0.5, col=(255, 255, 255), size=1.0, text=None, ref=None):
        s.fx.append([k, x, y, z, vx, vy, vz, life, life, col, size, text, ref])
        if len(s.fx) > 320: del s.fx[:-320]

    def sparks(s, x, y, z, n, col=(255, 200, 80), spd=90.0, dx=0.0, dy=0.0, spread=1.2):
        base = math.atan2(dy, dx) if (dx or dy) else None
        for _ in range(int(n)):
            a = base + random.uniform(-spread, spread) if base is not None else random.uniform(0, 2 * math.pi)
            v = random.uniform(0.35, 1.0) * spd
            s.fx_add('spark', x, y, z, math.cos(a) * v, math.sin(a) * v, random.uniform(10, 60), random.uniform(0.25, 0.55), col)

    def smoke(s, x, y, z, n, col=(120, 120, 124), rise=14.0):
        for _ in range(int(n)):
            s.fx_add('smoke', x + random.uniform(-2, 2), y + random.uniform(-2, 2), z, random.uniform(-5, 5), random.uniform(-5, 5),
                     rise * random.uniform(0.7, 1.3), random.uniform(0.9, 1.7), col, random.uniform(1.6, 3.0))

    def ring(s, x, y, col, r=12.0, life=0.4):
        s.fx_add('ring', x, y, life=life, col=col, size=r)

    def float_text(s, x, y, txt, col):
        s.fx_add('text', x, y, 16, random.uniform(-6, 6), 0, 24, 0.95, col, text=txt)

    def update_fx(s, dt):
        keep = []
        for f in s.fx:
            f[7] -= dt
            if f[7] <= 0: continue
            k = f[0]
            if k == 'spark':
                f[1] += f[4] * dt
                f[2] += f[5] * dt
                f[6] -= 190 * dt
                f[3] += f[6] * dt
                if f[3] < 0:
                    f[3] = 0.0
                    f[6] = -f[6] * 0.35
                    f[4] *= 0.5
                    f[5] *= 0.5
            elif k in ('smoke', 'skull'):
                f[1] += f[4] * dt
                f[2] += f[5] * dt
                f[3] += f[6] * dt
                if k == 'smoke': f[10] += dt * 2.2
            elif k == 'text':
                f[1] += f[4] * dt
                f[3] += f[6] * dt
                f[6] *= 0.94
            elif k == 'bolt':
                r = f[12]
                f[1], f[2] = r.x, r.y
                if r.out: continue
            keep.append(f)
        s.fx = keep
        s.vent_t -= dt
        if s.vent_t <= 0:                       # vapeur des bouches d'aération
            s.vent_t = random.uniform(0.07, 0.16)
            vx_, vy_ = random.choice(VENTS)
            s.smoke(vx_, vy_, 2, 1, (150, 150, 156), 26)
        goal = s.state == 'goal' and s.st < 3.0
        if random.random() < (14 if goal else 0.8) * dt:     # flashs d'appareils photo dans la foule
            side = random.random()
            if side < 0.5: x_, y_ = RW + random.uniform(20, 70), random.uniform(-20, RL + 20)
            elif side < 0.75: x_, y_ = random.uniform(-20, RW + 20), random.uniform(-70, -20)
            else: x_, y_ = random.uniform(-20, RW + 20), RL + random.uniform(20, 70)
            s.fx_add('flash', x_, y_, random.uniform(4, 14), life=0.12)
        if s.state == 'goal' and s.st < 1.6 and s.puck.in_net is not None:   # fontaine d'étincelles du filet
            e = s.puck.in_net
            col = s.kits[s.goal_info[0]]['j'] if s.goal_info else (255, 200, 80)
            s.sparks(CX + random.uniform(-6, 6), goal_y(e) - into(e) * 4, CROSSBAR, 2, random.choice((col, (255, 220, 120))), 70)
        # traînée de la rondelle
        pk = s.puck
        if pk.owner is None and pk.in_net is None and math.hypot(pk.vx, pk.vy) > 220:
            s.trail.append((pk.x, pk.y, pk.z))
            del s.trail[:-9]
        elif s.trail:
            s.trail.pop(0)
        s.zk = max(0.0, s.zk - dt * 0.35)

    def blood(s, x, y, nx, ny, n):
        for _ in range(int(n)):
            a = math.atan2(ny, nx) + random.uniform(-1.1, 1.1) if (nx or ny) else random.uniform(0, 2 * math.pi)
            v = random.uniform(20, 70)
            s.parts.append([x, y, random.uniform(5, 10), math.cos(a) * v, math.sin(a) * v, random.uniform(10, 50), 1.2])
        del s.parts[:-160]

    def update_parts(s, dt):
        keep = []
        for pt in s.parts:
            pt[0] += pt[3] * dt
            pt[1] += pt[4] * dt
            pt[5] -= 220 * dt
            pt[2] += pt[5] * dt
            pt[6] -= dt
            if pt[2] <= 0:
                s.decals.append((pt[0], pt[1], random.uniform(0.8, 2.0)))
                continue
            if pt[6] > 0: keep.append(pt)
        s.parts = keep
        del s.decals[:-140]

    def upd_play(s, dt):
        s.clock -= dt
        if s.clock <= 0:
            s.clock = 0.0
            s.end_period()
            return
        for p in s.pl:
            p.nopick -= dt
            p.check_cd -= dt
            p.recv_t += dt
            if p.stun > 0: p.stun -= dt
        s.assign_chasers()
        for t in (0, 1):
            if s.humans[t] is not None: s.human(t, dt)
        for p in s.pl:
            if p.out: continue
            if p.goalie: s.ai_goalie(p, dt)
            elif p is not s.ctrl[p.team]: s.ai_skater(p, dt)
        s.physics(dt, True)

    def upd_dead(s, dt):
        g = s.goal_info
        for p in s.pl:
            if p.out: continue
            if p.stun > 0: p.stun -= dt
            if s.state == 'goal' and g and g[1] is not None and p.team == g[0] and not p.goalie and p is not g[1]:
                s.goto(p, g[1].x, g[1].y, 0.7, dt)
            else:
                s.steer(p, 0, 0, dt)
        s.physics(dt, False)

    # ---------------------------------------------------------- contrôle humain
    def input_world(s, t, pd):
        ix, iy = pd.x, pd.y
        mag = min(1.0, math.hypot(ix, iy))
        if mag < 0.25:
            s.latch[t] = None
            return 0.0, 0.0, 0.0
        L = s.latch[t]
        if L is None:
            L = s.latch[t] = [s.cam_tgt, None]
        elif L[0] != s.cam_tgt:
            # la caméra a pivoté : on garde l'ancienne orientation tant que le stick ne change pas franchement
            if L[1] is None: L[1] = (ix / mag, iy / mag)
            elif ix / mag * L[1][0] + iy / mag * L[1][1] < 0.6: L[0], L[1] = s.cam_tgt, None
        yaw = L[0]
        fx, fy, rx, ry = math.sin(yaw), -math.cos(yaw), math.cos(yaw), math.sin(yaw)
        wx = ix * rx - iy * fx
        wy = ix * ry - iy * fy
        nx, ny, _ = norm(wx, wy)
        return nx, ny, mag

    def human(s, t, dt):
        pd = s.pad_of(t)
        p = s.ctrl[t]
        if p is None or pd is None: return
        pk = s.puck
        wx, wy, mag = s.input_world(t, pd)
        o = pk.owner
        if pd.ec:                       # changer de joueur : le plus près de la rondelle (sinon le suivant)
            qs = sorted((q for q in s.team[t] if not q.goalie and q.stun <= 0.3),
                        key=lambda q: (q.x - pk.x) ** 2 + (q.y - pk.y) ** 2)
            q = next((q for q in qs if q is not p), None)
            if q is not None:
                p.charge = -1.0
                s.ctrl[t] = p = q
                s.app.audio.play('blip', 0.5)
        if pd.ed and o is not p:
            s.start_strike(p, wx, wy)
        if pd.ea:
            if o is p: s.do_pass(p, wx, wy)
            elif o is not None and o.team == t: s.do_pass(o, 0, 0, target=p)     # appel de passe
            else: s.start_poke(p, wx, wy, mag)
        if pk.owner is p:
            if pd.b:
                p.charge = 0.0 if p.charge < 0 else min(1.0, p.charge + dt / 0.7)
            elif p.charge >= 0:
                s.do_shoot(p, wx, wy, p.charge)
                p.charge = -1.0
        else:
            p.charge = -1.0
            if pd.eb and p.check_cd <= 0 and p.stun <= 0:
                s.start_check(p, wx if mag else math.cos(p.face), wy if mag else math.sin(p.face))
        if s.assist(t):
            s.do_gestures(t)
            s.simple_switch(t, dt)
            p = s.ctrl[t]
            if p is None: return
            p.manual_t = 1.0 if mag > 0 else p.manual_t - dt
            if p.manual_t <= 0:
                if p.stun <= 0 and p.check_t <= 0 and p.poke_t <= 0: s.auto_move(p, dt)
                return
        if p.stun <= 0 and p.check_t <= 0:
            v = s.maxspd(p) * mag
            s.steer(p, wx * v, wy * v, dt)

    # ---------------------------------------------------------- tactile simplifié
    def assist(s, t):
        """Contrôles tactiles simplifiés pour le joueur 1 : patin automatique, gestes, aide à la visée."""
        return s.humans[t] == 0 and s.app.simple()

    def pick(s, x, y):
        """Joueur (ou 'puck') sous un point de l'écran."""
        v = s.view
        if v is None: return None
        best, bd = None, 1e9
        for p in s.pl:
            pr = v.proj(p.x, p.y)
            if pr is None: continue
            q = pr[2] / S_MID
            cy = pr[1] - 12 * Q * q
            d = math.hypot(x - pr[0], (y - cy) * 0.8)
            if d < 26 * Q * max(q, 0.8) and d < bd: best, bd = p, d
        pr = v.proj(s.puck.x, s.puck.y)
        if pr is not None:
            d = math.hypot(x - pr[0], y - pr[1])
            if d < 22 * Q and d < bd * 0.9: best = 'puck'
        return best

    def screen_to_world_dir(s, dx, dy):
        yaw = s.cam_tgt
        fx, fy, rx, ry = math.sin(yaw), -math.cos(yaw), math.cos(yaw), math.sin(yaw)
        wx, wy, _ = norm(dx * rx - dy * fx, dx * ry - dy * fy)
        return wx, wy

    def do_gestures(s, t):
        pk = s.puck
        for g in s.app.take_gestures():
            p = s.ctrl[t]
            if p is None: return
            o = pk.owner
            if g[0] == 'tap':
                hit = s.pick(g[1], g[2])
                if o is p:
                    if isinstance(hit, Player) and hit.team == t and not hit.goalie and hit is not p:
                        s.do_pass(p, 0, 0, target=hit)
                    elif s.view is not None:
                        w = s.view.unproj(g[1], g[2])
                        if w is not None:
                            dx, dy, _ = norm(w[0] - p.x, w[1] - p.y)
                            s.do_pass(p, dx, dy)
                elif o is not None and o.team == t:
                    if isinstance(hit, Player) and hit.team == t and not hit.goalie: s.do_pass(o, 0, 0, target=hit)
                elif isinstance(hit, Player) and hit.team == t and not hit.goalie:
                    s.ctrl[t] = hit
                    hit.manual_t = 0.0
                    s.app.audio.play('blip', 0.5)
                elif isinstance(hit, Player) and hit.team != t and not hit.goalie:
                    reach = WEAPONS[p.weapon]['reach'] if p.weapon else 10
                    if math.hypot(hit.x - p.x, hit.y - p.y) < reach + 10: s.start_strike(p, hit.x - p.x, hit.y - p.y)
                    else:
                        q = s.nearest(t, hit.x, hit.y) or p
                        s.ctrl[t] = q
                        q.hunt, q.hunt_t, q.manual_t = hit, 3.0, 0.0
                else:
                    if math.hypot(pk.x - p.x, pk.y - p.y) < 30: s.start_poke(p, pk.x - p.x, pk.y - p.y)
                    else:
                        q = s.nearest(t, pk.x, pk.y) or p
                        s.ctrl[t] = q
                        q.manual_t = 0.0
            elif g[0] == 'swipe':
                wx, wy = s.screen_to_world_dir(g[1], g[2])
                if o is p:
                    s.do_shoot(p, wx, wy, clamp((g[3] - 30 * Q) / (110 * Q), 0, 1))
                elif p.check_cd <= 0:
                    s.start_check(p, wx, wy)

    def simple_switch(s, t, dt):
        """En défense ou sur une rondelle libre, le contrôle passe au joueur le plus près de la rondelle."""
        s.sw_t -= dt
        p = s.ctrl[t]
        pk = s.puck
        o = pk.owner
        if s.sw_t > 0 or (o is not None and o.team == t) or (p is not None and p.hunt is not None): return
        tx, ty = (o.x, o.y) if o else (pk.x, pk.y)
        q = s.nearest(t, tx, ty)
        if q is None or q is p: return
        dp = math.hypot(p.x - tx, p.y - ty) if p else 1e9
        if dp - math.hypot(q.x - tx, q.y - ty) > 22:
            s.ctrl[t] = q
            q.manual_t = 0.0
            s.sw_t = 0.5

    def auto_move(s, p, dt):
        """Patin automatique du joueur contrôlé (mode tactile simplifié)."""
        pk = s.puck
        o = pk.owner
        if o is p:
            s.carrier_move(p, dt)
            return
        if p.hunt is not None:
            p.hunt_t -= dt
            h = p.hunt
            if p.hunt_t <= 0 or h.stun > 0 or h.out:
                p.hunt = None
            else:
                s.goto(p, h.x + h.vx * 0.25, h.y + h.vy * 0.25, 1.0, dt)
                reach = WEAPONS[p.weapon]['reach'] if p.weapon else 10
                if math.hypot(h.x - p.x, h.y - p.y) < reach + 4 and p.strike_cd <= 0:
                    s.start_strike(p, h.x - p.x, h.y - p.y)
                    p.hunt = None
                return
        if o is None or o.team != p.team:
            tx, ty = (o.x + o.vx * 0.25, o.y + o.vy * 0.25) if o else (pk.x + pk.vx * 0.15, pk.y + pk.vy * 0.15)
            s.goto(p, tx, ty, 1.0, dt)
        else:
            tx, ty = s.support_pos(p)
            s.goto(p, tx, ty, 0.92, dt)

    def nearest(s, t, x, y, exclude=None):
        best, bd = None, 1e18
        for q in s.team[t]:
            if q.goalie or q is exclude or q.stun > 0.3 or q.out: continue
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: best, bd = q, d
        return best

    # ---------------------------------------------------------- mouvements
    def steer(s, p, tx, ty, dt, brake=False):
        dvx, dvy = tx - p.vx, ty - p.vy
        d = math.hypot(dvx, dvy)
        if abs(tx) + abs(ty) < 1e-6 and not brake: m = p.glide * dt     # stick lâché : on glisse
        else: m = 270 * p.spd * p.acc * dt
        if d > m:
            dvx, dvy = dvx / d * m, dvy / d * m
        p.vx += dvx
        p.vy += dvy

    def goto(s, p, x, y, f, dt):
        dx, dy, d = norm(x - p.x, y - p.y)
        sp = s.maxspd(p) * f
        if d < 26: sp *= (d - 3) / 23
        if d < 3: sp = 0
        s.steer(p, dx * sp, dy * sp, dt, brake=True)

    def start_poke(s, p, dx, dy, mag=1.0):
        """Poke check : coup de bâton allongé vers la rondelle."""
        if p.poke_cd > 0 or p.stun > 0 or p.check_t > 0: return
        pk = s.puck
        tx, ty, d = norm(pk.x - p.x, pk.y - p.y)
        if d < 26 or not mag:           # rondelle proche : le bâton va vers elle
            dx, dy = tx, ty
        dx, dy, _ = norm(dx, dy)
        if dx == 0 and dy == 0: dx, dy = math.cos(p.face), math.sin(p.face)
        p.face = math.atan2(dy, dx)
        p.pdx, p.pdy = dx, dy
        p.poke_t = 0.24
        p.poke_cd = 0.55
        p.poke_hit = False
        p.vx += dx * 22
        p.vy += dy * 22
        s.app.audio.play('stick', 0.6)

    def update_poke(s, p, dt):
        p.poke_t -= dt
        if p.poke_hit: return
        pk = s.puck
        p.face = math.atan2(p.pdy, p.pdx)
        bx, by = s.blade(p, 13)
        if (bx - pk.x) ** 2 + (by - pk.y) ** 2 > 7 ** 2 or pk.z > 5: return
        o = pk.owner
        if o is not None and o.team != p.team:
            p.poke_hit = True
            if random.random() < 0.72 * s.dfac(p.team, 'steal'):
                s.loose(o, p.pdx * 85 + o.vx * 0.3 + random.uniform(-25, 25), p.pdy * 85 + o.vy * 0.3 + random.uniform(-25, 25))
                o.nopick = 0.6
                pk.last = p
                s.app.audio.play('stick')
        elif o is None and p.nopick <= 0 and math.hypot(pk.vx, pk.vy) < 260:
            p.poke_hit = True
            s.gain(p)

    def start_check(s, p, dx, dy):
        dx, dy, _ = norm(dx, dy)
        if dx == 0 and dy == 0: dx, dy = math.cos(p.face), math.sin(p.face)
        p.check_t = 0.28
        p.check_cd = 0.9
        sp = max(math.hypot(p.vx, p.vy), 112)
        p.vx, p.vy = dx * sp, dy * sp
        p.face = math.atan2(dy, dx)

    def hit(s, p, q):
        nx, ny, _ = norm(q.x - p.x, q.y - p.y)
        q.stun = 1.1
        q.charge = -1.0
        q.vx, q.vy = nx * 80, ny * 80
        p.vx *= 0.35
        p.vy *= 0.35
        p.check_t = 0.0
        p.hits += 1
        s.hitc[p.team] += 1
        s.shake = 3.0
        s.app.audio.play('hit')
        s.ring(q.x, q.y, (200, 196, 188), 12, 0.35)
        s.sparks(q.x, q.y, 8, 8, (255, 255, 255), 70)
        s.smoke(q.x, q.y, 1, 3, (110, 106, 100), 6)
        s.float_text(q.x, q.y, random.choice(BAM), (255, 230, 90))
        if s.puck.owner is q:
            s.loose(q, nx * 55 + random.uniform(-40, 40), ny * 55 + random.uniform(-40, 40))

    def physics(s, dt, live):
        pk = s.puck
        act = [p for p in s.pl if not p.out]
        for p in act:
            if p.strike_t > 0:
                if live and p.stun <= 0: s.update_strike(p, dt)
                else: p.strike_t = 0.0
            if p.stun > 0:
                p.vx *= max(0.0, 1 - 2.6 * dt)
                p.vy *= max(0.0, 1 - 2.6 * dt)
            if p.poke_cd > 0: p.poke_cd -= dt
            if p.poke_t > 0:
                if live and p.stun <= 0: s.update_poke(p, dt)
                else: p.poke_t = 0.0
            if p.check_t > 0:
                p.check_t -= dt
                if live:
                    for q in s.team[1 - p.team]:
                        if q.goalie or q.stun > 0 or q.out: continue
                        if q is not pk.owner and (q.x - pk.x) ** 2 + (q.y - pk.y) ** 2 > 30 ** 2: continue
                        if (q.x - p.x) ** 2 + (q.y - p.y) ** 2 < 12.5 ** 2:
                            s.hit(p, q)
                            break
            p.x += p.vx * dt
            p.y += p.vy * dt
            sp = math.hypot(p.vx, p.vy)
            if p.stun <= 0 and p.poke_t <= 0 and p.strike_t <= 0:
                # regarde où il patine quand il va vite, sinon la rondelle (patin arrière) ; seuil double
                # pour ne pas alterner d'une image à l'autre (ça faisait tourner les joueurs sur eux-mêmes)
                if p.goalie: p.fmode = 0
                elif pk.owner is p or sp > 48: p.fmode = 1
                elif sp < 30: p.fmode = 0
                if p.fmode == 1 and sp > 6:
                    a = math.atan2(p.vy, p.vx)
                    rate = 7.0 if pk.owner is p else 9.0
                else:
                    a = math.atan2(pk.y - p.y, pk.x - p.x)
                    rate = 5.0
                d_ = angdiff(p.face, a)
                if abs(d_) > 0.05: p.face += clamp(d_, -rate * dt, rate * dt)
            p.anim += sp * dt * 0.085
            if live and not p.goalie and p.stun <= 0:
                if p.hover and sp > 55 and random.random() < 22 * dt:
                    s.fx_add('glow', p.x - p.vx * 0.03, p.y - p.vy * 0.03, life=0.4, col=mix(TEAMS[s.ti[p.team]]['c1'], (160, 250, 255), 0.5))
                elif not p.hover and getattr(p, 'lastsp', 0) - sp > 150 * dt and sp > 25 and random.random() < 0.6:
                    s.sparks(p.x, p.y, 0.5, 2, (255, 200, 110), 50, p.vx, p.vy, 0.6)
            p.lastsp = sp
            x, y, nx, ny, hitb = rink_clamp(p.x, p.y, p.r)
            if hitb:
                p.x, p.y = x, y
                vn = p.vx * nx + p.vy * ny
                if vn < 0:
                    p.vx -= 1.35 * vn * nx
                    p.vy -= 1.35 * vn * ny
            for e in (0, 1):
                s.push_box(p, *net_box(e, p.r * 0.6))
        n = len(act)
        for i in range(n):
            a = act[i]
            if a.ko_t > 0: continue
            for j in range(i + 1, n):
                b = act[j]
                if b.ko_t > 0: continue
                dx, dy = b.x - a.x, b.y - a.y
                R = a.r + b.r
                d2 = dx * dx + dy * dy
                if d2 >= R * R or d2 < 1e-9: continue
                d = math.sqrt(d2)
                nx, ny = dx / d, dy / d
                push = (R - d) / 2
                wa, wb = (0.2, 1.8) if a.goalie else (1.8, 0.2) if b.goalie else (1.0, 1.0)
                a.x -= nx * push * wa
                a.y -= ny * push * wa
                b.x += nx * push * wb
                b.y += ny * push * wb
                vr = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
                if vr < 0:
                    k = vr * 0.4
                    a.vx += k * nx
                    a.vy += k * ny
                    b.vx -= k * nx
                    b.vy -= k * ny
                if live and a.team != b.team:
                    if pk.owner is a: s.contact_steal(a, b, dt)
                    elif pk.owner is b: s.contact_steal(b, a, dt)
        if live: s.update_puck(dt)
        elif pk.in_net is None and s.state != 'stop' and pk.owner is None:
            s.move_puck_free(dt, False)

    def push_box(s, p, x0, y0, x1, y1):
        if not (x0 < p.x < x1 and y0 < p.y < y1): return
        dl, dr, dt_, db = p.x - x0, x1 - p.x, p.y - y0, y1 - p.y
        m = min(dl, dr, dt_, db)
        if m == dl: p.x, p.vx = x0, min(p.vx, 0)
        elif m == dr: p.x, p.vx = x1, max(p.vx, 0)
        elif m == dt_: p.y, p.vy = y0, min(p.vy, 0)
        else: p.y, p.vy = y1, max(p.vy, 0)

    # ---------------------------------------------------------- rondelle
    def blade(s, p, k=8.0):
        c, sn = math.cos(p.face), math.sin(p.face)
        return p.x + c * k - sn * 1.5, p.y + sn * k + c * 1.5

    def loose(s, o, vx=None, vy=None):
        pk = s.puck
        pk.owner = None
        pk.vx = o.vx * 0.8 + random.uniform(-35, 35) if vx is None else vx
        pk.vy = o.vy * 0.8 + random.uniform(-35, 35) if vy is None else vy
        pk.last = o
        pk.shot = pk.pass_to = None
        pk.rolled = set()
        o.nopick = 0.45
        o.charge = -1.0

    def gain(s, p):
        pk = s.puck
        prev = pk.last
        was_pass = pk.pass_to is p
        pk.owner = p
        pk.shot = pk.pass_to = None
        pk.rolled = set()
        pk.last = p
        if pk.chain and pk.chain[0].team != p.team: pk.chain = []
        if not pk.chain or pk.chain[0] is not p: pk.chain.insert(0, p)
        del pk.chain[3:]
        p.recv_t = 0.0
        s.app.audio.play('catch')
        for t in (0, 1):
            if s.humans[t] is None: continue
            if p.team == t: s.ctrl[t] = p
            elif s.cfg['autosw'] and (prev is None or prev.team == t or prev.goalie):
                c = s.ctrl[t]
                if c is None or math.hypot(c.x - p.x, c.y - p.y) > 26:
                    s.ctrl[t] = s.nearest(t, p.x, p.y) or c
        pd = s.pad_of(p.team)
        if was_pass and pd and s.ctrl[p.team] is p and pd.b:
            wx, wy, _ = s.input_world(p.team, pd)
            s.do_shoot(p, wx, wy, 0.55, onetimer=True)

    def contact_steal(s, c, o, dt):
        if o.stun > 0 or c.stun > 0: return
        bx, by = s.blade(o, 7)
        pk = s.puck
        if (bx - pk.x) ** 2 + (by - pk.y) ** 2 > 9 ** 2 and (o.x - pk.x) ** 2 + (o.y - pk.y) ** 2 > 8 ** 2: return
        if random.random() < 0.6 * s.dfac(o.team, 'steal') * dt:
            s.app.audio.play('stick')
            if random.random() < 0.5:
                pk.owner = None
                s.gain(o)
            else:
                s.loose(c)

    def pick_pass_target(s, p, dx, dy):
        if abs(dx) + abs(dy) < 0.2: dx, dy = math.cos(p.face), math.sin(p.face)
        best, bs = None, -9.0
        for q in s.team[p.team]:
            if q is p or q.goalie or q.stun > 0 or q.out: continue
            vx, vy, d = norm(q.x - p.x, q.y - p.y)
            if d < 14 or d > 280: continue
            c = vx * dx + vy * dy
            if c < 0.35: continue
            sc = c * 2 - d / 320 - s.lane_block(p, q) * 1.1
            if sc > bs: best, bs = q, sc
        return best

    def lane_block(s, p, q):
        ax, ay = p.x, p.y
        bx, by = q.x, q.y
        L2 = (bx - ax) ** 2 + (by - ay) ** 2 or 1
        n = 0
        for o in s.team[1 - p.team]:
            t = clamp(((o.x - ax) * (bx - ax) + (o.y - ay) * (by - ay)) / L2, 0, 1)
            if (ax + (bx - ax) * t - o.x) ** 2 + (ay + (by - ay) * t - o.y) ** 2 < 9 ** 2: n += 1
        return n

    def do_pass(s, p, dx, dy, target=None):
        pk = s.puck
        if pk.owner is not p: return
        q = target or s.pick_pass_target(p, dx, dy)
        if q is not None:
            d = math.hypot(q.x - p.x, q.y - p.y)
            sp = clamp(175 + d * 0.65, 190, 310)
            lt = d / sp * 0.85
            ux, uy, _ = norm(q.x + q.vx * lt - pk.x, q.y + q.vy * lt - pk.y)
        else:
            ux, uy, _ = norm(dx, dy) if abs(dx) + abs(dy) > 0.2 else (math.cos(p.face), math.sin(p.face), 1)
            sp = 230
        pk.owner = None
        pk.vx, pk.vy = ux * sp, uy * sp
        pk.vz = 0.0
        pk.pass_to = q
        pk.shot = None
        pk.rolled = set()
        pk.last = p
        p.nopick = 0.3
        p.charge = -1.0
        s.app.audio.play('pass')
        if q is not None and s.humans[p.team] is not None and s.ctrl[p.team] is p:
            s.ctrl[p.team] = q

    def do_shoot(s, p, ax, ay, charge, onetimer=False):
        pk = s.puck
        if pk.owner is not p: return
        end = s.attack_end[p.team]
        gy = goal_y(end)
        if abs(ax) > 0.25: aim = clamp(ax * 1.7, -1, 1)
        elif s.assist(p.team):        # aide : le coin que le gardien couvre le moins
            g = s.goalies[1 - p.team]
            aim = (-1 if g.x > CX else 1) * random.uniform(0.6, 1.0)
        else: aim = random.choice((-1, 1)) * random.uniform(0.3, 1.0)
        tx, ty = CX + aim * (NET_HW - 1.8), gy - into(end) * 1.0
        ux, uy, d = norm(tx - pk.x, ty - pk.y)
        sig = (0.042 + 0.035 * charge) * s.dfac(p.team, 'aim') / TEAMS[s.ti[p.team]]['sh']
        if s.assist(p.team): sig *= 0.7
        a = math.atan2(uy, ux) + random.gauss(0, sig)
        sp = 255 + 215 * charge + (35 if onetimer else 0)
        pk.owner = None
        pk.vx, pk.vy = math.cos(a) * sp, math.sin(a) * sp
        pk.vz = random.uniform(0, 12) + charge * random.uniform(8, 36)
        pk.shot = dict(by=p, x=pk.x, d=d, onet=onetimer, counted=False)
        pk.pass_to = None
        pk.rolled = set()
        pk.last = p
        p.nopick = 0.35
        p.shots += 1
        s.app.audio.play('slap' if charge > 0.45 or onetimer else 'wrist')
        if charge > 0.45 or onetimer:
            s.ring(pk.x, pk.y, (255, 230, 160), 8 + charge * 8, 0.3)
            s.sparks(pk.x, pk.y, 1, 6, (255, 210, 120), 80, -math.cos(a), -math.sin(a), 1.0)
            s.smoke(pk.x, pk.y, 1, 2, (130, 128, 124), 8)
            s.shake = max(s.shake, 1.2 + charge * 1.5)

    def update_puck(s, dt):
        pk = s.puck
        if pk.in_net is not None: return
        o = pk.owner
        if o is not None:
            if o.stun > 0:
                s.loose(o)
                return
            wob = math.sin(s.time * 13 + o.idx) * 1.2
            bx, by = s.blade(o)
            bx += -math.sin(o.face) * wob
            by += math.cos(o.face) * wob
            ox, oy = pk.x, pk.y
            x, y, _, _, _ = rink_clamp(bx, by, PKR)
            pk.x, pk.y, pk.z = x, y, 0.0
            pk.vx, pk.vy = o.vx, o.vy
            # tir « en voleur » : la rondelle portée peut entrer dans le filet
            for e in (0, 1):
                if s.cross_goal(e, ox, oy, 0.0): return
                x0, y0, x1, y1 = net_box(e)
                if x0 < pk.x < x1 and y0 < pk.y < y1: s.loose(o, -pk.vx * 0.3, -pk.vy * 0.3)
            # le gardien peut piquer la rondelle
            for g in s.goalies:
                if g.team != o.team and (g.x - pk.x) ** 2 + (g.y - pk.y) ** 2 < 9 ** 2 and random.random() < 2.2 * dt:
                    gy = goal_y(s.own_end(g.team))
                    s.loose(o, random.uniform(-60, 60), into(s.own_end(g.team)) * 90)
                    s.app.audio.play('pad')
                    return
            return
        s.move_puck_free(dt, True)

    def move_puck_free(s, dt, live):
        pk = s.puck
        sp = math.hypot(pk.vx, pk.vy)
        n = max(1, int(sp * dt / 2.5) + 1)
        h = dt / n
        for _ in range(n):
            ox, oy = pk.x, pk.y
            pk.x += pk.vx * h
            pk.y += pk.vy * h
            if pk.z > 0 or pk.vz > 0:
                pk.vz -= 170 * h
                pk.z += pk.vz * h
                if pk.z <= 0:
                    pk.z = 0.0
                    pk.vz = -pk.vz * 0.3 if pk.vz < -25 else 0.0
            x, y, nx, ny, hitb = rink_clamp(pk.x, pk.y, PKR)
            if hitb:
                pk.x, pk.y = x, y
                vn = pk.vx * nx + pk.vy * ny
                if vn < 0:
                    if vn < -55 and live:
                        s.app.audio.play('board', min(1, -vn / 250))
                        s.sparks(pk.x, pk.y, 2, min(10, -vn / 30), (255, 190, 90), 60 - vn * 0.2, nx, ny, 1.1)
                        if vn < -170: s.ring(pk.x, pk.y, (255, 200, 120), 7, 0.25)
                    tx, ty = pk.vx - vn * nx, pk.vy - vn * ny
                    pk.vx = tx * 0.9 - vn * 0.55 * nx
                    pk.vy = ty * 0.9 - vn * 0.55 * ny
                    pk.pass_to = None
            for e in (0, 1):
                if s.puck_net(e, ox, oy, live): return
            if not live: continue
            if s.puck_goalies(): return
            if s.puck_pickups(): return
        sp = math.hypot(pk.vx, pk.vy)
        if sp > 0:
            dec = (6 + 0.3 * sp) * dt if pk.z > 0 else (18 + 0.32 * sp) * dt
            k = max(0.0, sp - dec) / sp
            pk.vx *= k
            pk.vy *= k
        if sp < 170: pk.rolled = {g for g in pk.rolled if g.goalie} if sp > 60 else set()
        if sp < 120 and pk.pass_to is not None and math.hypot(pk.x - pk.pass_to.x, pk.y - pk.pass_to.y) > 60:
            pk.pass_to = None

    def cross_goal(s, e, ox, oy, z):
        pk = s.puck
        gy = goal_y(e)
        ii = into(e)
        a = (oy - gy) * ii
        b = (pk.y - gy) * ii
        if a > 0 >= b:
            t = a / (a - b)
            xc = ox + (pk.x - ox) * t
            if abs(xc - CX) < NET_HW - PKR * 0.6 and z < CROSSBAR:
                s.score_goal(e)
                return True
        return False

    def puck_net(s, e, ox, oy, live):
        pk = s.puck
        gy = goal_y(e)
        sp = math.hypot(pk.vx, pk.vy)
        if pk.z < CROSSBAR + 1:
            for px_ in (CX - NET_HW, CX + NET_HW):
                dx, dy = pk.x - px_, pk.y - gy
                d = math.hypot(dx, dy)
                if d < PKR + 1.3 and d > 1e-6:
                    nx, ny = dx / d, dy / d
                    vn = pk.vx * nx + pk.vy * ny
                    if vn < 0:
                        pk.vx -= 1.75 * vn * nx
                        pk.vy -= 1.75 * vn * ny
                    pk.x, pk.y = px_ + nx * (PKR + 1.35), gy + ny * (PKR + 1.35)
                    if live and sp > 80:
                        s.app.audio.play('post')
                        s.sparks(pk.x, pk.y, 4, 12, (255, 240, 180), 120, nx, ny, 1.3)
                        s.ring(pk.x, pk.y, (255, 255, 255), 9, 0.3)
                        if pk.shot: s.flash('post', 1.2)
        if live and s.cross_goal(e, ox, oy, pk.z): return True
        if pk.z < CROSSBAR:
            x0, y0, x1, y1 = net_box(e, PKR)
            if x0 < pk.x < x1 and y0 < pk.y < y1:
                ii = into(e)
                dl, dr = pk.x - x0, x1 - pk.x
                dbk = (pk.y - y0) if e == 0 else (y1 - pk.y)
                m = min(dl, dr, dbk)
                if m == dl: pk.x, pk.vx = x0, -abs(pk.vx) * 0.5
                elif m == dr: pk.x, pk.vx = x1, abs(pk.vx) * 0.5
                else:
                    if e == 0: pk.y, pk.vy = y0, -abs(pk.vy) * 0.5
                    else: pk.y, pk.vy = y1, abs(pk.vy) * 0.5
        return False

    def puck_goalies(s):
        pk = s.puck
        sp = math.hypot(pk.vx, pk.vy)
        for g in s.goalies:
            if g in pk.rolled: continue
            dx, dy = pk.x - g.x, pk.y - g.y
            if dx * dx + dy * dy > 9.5 ** 2 or pk.z > 11: continue
            own = s.own_end(g.team)
            ii = into(own)
            if sp < 75:
                pk.rolled.add(g)
                s.goalie_slow(g)
                return s.state != 'play'
            if pk.vy * ii >= 0: continue
            pk.rolled.add(g)
            shot = pk.shot
            if shot:
                pr = 0.74 * TEAMS[s.ti[g.team]]['gk'] * s.dfac(g.team, 'goalie')
                pr -= max(0, sp - 250) / 1000
                if shot['onet']: pr -= 0.14
                if s.time - s.last_save < 1.1: pr -= 0.2
                if abs(shot['x'] - CX) > 50: pr += 0.06
                if math.hypot(g.vx, g.vy) > 45: pr -= 0.05
                pr += clamp((shot['d'] - 60) / 600, 0, 0.08)
                pr = clamp(pr, 0.25, 0.97)
            else:
                pr = 0.97
            if random.random() < pr:
                s.save(g, shot, sp)
                return s.state != 'play'
        return False

    def save(s, g, shot, sp):
        pk = s.puck
        s.sparks(pk.x, pk.y, 3, 7, (240, 240, 250), 80)
        ii = into(s.own_end(g.team))
        if shot and not shot['counted']:
            shot['counted'] = True
            s.sog[1 - g.team] += 1
            g.saves += 1
        s.app.audio.play('pad')
        pk.chain = [g]
        pk.last = g
        if shot and sp < 340 and random.random() < 0.42:
            s.freeze(g)
            return
        pk.vx = random.uniform(-0.9, 0.9) * sp * 0.3
        pk.vy = ii * sp * random.uniform(0.2, 0.34)
        pk.vz = 0.0
        pk.z = min(pk.z, 2.0)
        pk.shot = None
        pk.pass_to = None
        s.last_save = s.time
        if shot: s.flash('save', 0.9)

    def freeze(s, g):
        pk = s.puck
        pk.vx = pk.vy = pk.vz = 0.0
        pk.z = 0.0
        pk.x, pk.y = g.x, g.y + into(s.own_end(g.team)) * 3
        s.state = 'stop'
        s.st = 0.0
        s.app.audio.play('whistle')
        s.flash('save', 1.4)
        s.fo_spot = min(FO_DOTS, key=lambda d: (d[0] - pk.x) ** 2 + (d[1] - pk.y) ** 2)

    def goalie_slow(s, g):
        pk = s.puck
        if any((q.x - pk.x) ** 2 + (q.y - pk.y) ** 2 < 26 ** 2 for q in s.team[1 - g.team] if not q.goalie and not q.out):
            pk.chain = [g]
            s.freeze(g)
            return
        q = s.nearest(g.team, g.x, g.y)
        if q is None: return
        ux, uy, d = norm(q.x - pk.x, q.y - pk.y)
        pk.vx, pk.vy = ux * 200, uy * 200
        pk.pass_to = q
        pk.last = g
        pk.chain = [g]
        g.nopick = 0.5
        s.app.audio.play('pass')

    def puck_pickups(s):
        pk = s.puck
        if pk.z > 5: return False
        sp = math.hypot(pk.vx, pk.vy)
        best, bd = None, 99.0
        for p in s.skaters:
            if p.stun > 0 or p.nopick > 0 or p.out: continue
            bx, by = s.blade(p, 7)
            d = min(math.hypot(pk.x - bx, pk.y - by), math.hypot(pk.x - p.x, pk.y - p.y) + 1.5)
            rad = 10.0 if p is pk.pass_to else 9.0 if (s.ctrl[p.team] is p and s.assist(p.team)) else 6.5
            if d > rad: continue
            if p in pk.rolled: continue
            if sp > 240 and p is not pk.pass_to:
                pk.rolled.add(p)
                if random.random() < 0.3:
                    a = math.atan2(pk.vy, pk.vx) + random.uniform(-1.2, 1.2)
                    pk.vx, pk.vy = math.cos(a) * sp * 0.45, math.sin(a) * sp * 0.45
                    pk.shot = None
                    pk.last = p
                    s.app.audio.play('stick')
                continue
            if pk.pass_to is not None and p.team != pk.pass_to.team:
                pk.rolled.add(p)
                if random.random() > 0.55 * s.dfac(p.team, 'steal'): continue
            if d < bd: best, bd = p, d
        if best is not None:
            s.gain(best)
            return True
        return False

    def score_goal(s, e):
        pk = s.puck
        t = 0 if s.attack_end[0] == e else 1
        s.score[t] += 1
        if not (pk.shot and pk.shot['counted']): s.sog[t] += 1
        scorer = pk.chain[0] if pk.chain and pk.chain[0].team == t and not pk.chain[0].goalie else None
        if scorer is None and pk.owner is not None and pk.owner.team == t: scorer = pk.owner
        assists = [q for q in pk.chain[1:3] if q.team == t and q is not scorer] if scorer else []
        if scorer: scorer.g += 1
        for q in assists: q.a += 1
        s.goal_info = (t, scorer, assists)
        gy = goal_y(e)
        if pk.owner is not None:
            pk.owner.nopick = 1.0
        pk.owner = None
        pk.in_net = e
        pk.x = clamp(pk.x, CX - NET_HW + 2, CX + NET_HW - 2)
        pk.y = gy - into(e) * 4
        pk.vx = pk.vy = pk.vz = 0.0
        pk.z = 0.0
        s.state = 'goal'
        s.st = 0.0
        s.shake = 4.0
        s.ring(CX, gy, (255, 80, 60), 26, 0.7)
        s.ring(CX, gy, (255, 220, 120), 16, 0.5)
        s.zk = 0.12
        s.slow = 0.45
        s.flash('goal', 3.2)
        s.app.audio.play('horn')
        s.app.audio.play('crowd', 0.8)
        if s.humans[t] is not None or s.demo: s.app.audio.play('charge', 0.8)

    def after_goal(s):
        if s.period >= 4:
            s.finish()
        else:
            s.faceoff(CX, RL / 2)

    def end_period(s):
        s.app.audio.play('horn')
        s.app.audio.play('whistle')
        s.state = 'pend'
        s.st = 0.0
        if s.period >= 3 and (s.score[0] != s.score[1] or s.period >= 4):
            s.finish()

    def next_period(s):
        s.period += 1
        s.attack_end = [1 - x for x in s.attack_end]
        s.clock = s.plen if s.period <= 3 else min(s.plen, 180)
        s.faceoff(CX, RL / 2)

    def finish(s):
        s.state = 'over'
        s.st = 0.0
        s.result = s.stars()

    def stars(s):
        w = 0 if s.score[0] > s.score[1] else 1 if s.score[1] > s.score[0] else None
        def val(p):
            v = p.g * 3 + p.a * 2 + p.hits * 0.4 + p.saves * 0.22 + p.shots * 0.15 + p.kos * 1.2
            if w is not None and p.team == w: v += 0.6
            if p.goalie and s.score[1 - p.team] == 0: v += 2.5
            return v + random.random() * 0.01
        return sorted(s.pl, key=val, reverse=True)[:3]

    def flash(s, k, t):
        s.msg = k
        s.msg_t = t

    # ---------------------------------------------------------- IA
    def assign_chasers(s):
        pk = s.puck
        o = pk.owner
        for t in (0, 1):
            s.chaser[t] = None
            if o is not None and o.team == t: continue
            tx, ty = (o.x + o.vx * 0.2, o.y + o.vy * 0.2) if o else (pk.x + pk.vx * 0.15, pk.y + pk.vy * 0.15)
            hc = s.ctrl[t]
            best, bd = None, 1e18
            for p in s.team[t]:
                if p.goalie or p.stun > 0 or p is hc or p.out: continue
                d = (p.x - tx) ** 2 + (p.y - ty) ** 2
                if d < bd: best, bd = p, d
            if hc is not None and o is not None and (hc.x - tx) ** 2 + (hc.y - ty) ** 2 < bd: best = None
            s.chaser[t] = best

    def ai_skater(s, p, dt):
        if p.stun > 0 or p.check_t > 0 or p.strike_t > 0: return
        pk = s.puck
        o = pk.owner
        t = p.team
        if o is p: return s.ai_carrier(p, dt)
        if p.weapon is not None and p.strike_cd <= 0:
            W = WEAPONS[p.weapon]
            ag = TEAMS[s.ti[t]]['aggr'] * s.dfac(t, 'aggr')
            for q in s.team[1 - t]:
                if q.out or q.ko_t > 0 or q.goalie: continue
                d = math.hypot(q.x - p.x, q.y - p.y)
                if d > W['reach'] + 3: continue
                rate = (0.16 if q is o else 0.012) * ag
                if random.random() < rate * dt:
                    s.start_strike(p, q.x - p.x, q.y - p.y)
                    return
        ours = (o is not None and o.team == t) or (o is None and pk.last is not None and pk.last.team == t and p is not s.chaser[t])
        if p is s.chaser[t]:
            if o is not None:
                tx, ty = o.x + o.vx * 0.25, o.y + o.vy * 0.25
                d = math.hypot(o.x - p.x, o.y - p.y)
                if d < 17 and p.check_cd <= 0 and random.random() < 0.22 * s.dfac(t, 'aggr') * dt and (o.x - p.x) * math.cos(p.face) + (o.y - p.y) * math.sin(p.face) > 0:
                    s.start_check(p, o.x - p.x, o.y - p.y)
                    return
                if d < 18 and p.poke_cd <= 0 and random.random() < 0.35 * s.dfac(t, 'aggr') * dt:
                    s.start_poke(p, 0, 0, 0)
            else:
                tx, ty = pk.x + pk.vx * 0.15, pk.y + pk.vy * 0.15
            s.goto(p, tx, ty, 1.0, dt)
            return
        tx, ty = s.support_pos(p) if ours else s.defend_pos(p)
        s.goto(p, tx, ty, 0.92, dt)

    def support_pos(s, p):
        t = p.team
        pk = s.puck
        pu = s.u(t, pk.y)
        wob = math.sin(s.time * 0.9 + p.idx * 1.7) * 9
        if p.role in ('LD', 'RD'):
            u = 236 if pu > 230 else clamp(pu - 62, 30, 215)
            lane = LANE[p.role] * 1.15
        else:
            if pu > 222:
                lane, u = {'C': (0, 288), 'LW': (-40, 304), 'RW': (40, 298)}[p.role]
                lane += wob
                u += wob * 0.6
            else:
                u = clamp(pu + 55, 70, 300)
                lane = LANE[p.role] + wob
        return s.wx(t, lane), s.wy(t, u)

    def defend_pos(s, p):
        t = p.team
        pk = s.puck
        own = s.own_end(t)
        gy = goal_y(own)
        ii = into(own)
        px_, py_ = pk.x, pk.y
        pu = s.u(t, py_)
        if p.role in ('LD', 'RD'):
            side = s.wx(t, LANE[p.role]) - CX
            if pu < 190:
                nx, ny, d = norm(px_ - CX, py_ - gy)
                k = min(42.0, d * 0.45)
                tx, ty = CX + nx * k + side * 0.45, gy + ny * k
                if (ty - gy) * ii < 10: ty = gy + ii * 10
                return tx, ty
            return CX + side, s.wy(t, clamp(pu - 55, 50, 190))
        mk = MARK[p.role]
        q = next(x for x in s.team[1 - t] if x.role == mk)
        if q.out:
            q = s.puck
        tx = q.x + (CX - q.x) * 0.2
        ty = q.y + (gy + ii * 12 - q.y) * 0.25
        return tx, ty

    def ai_carrier(s, p, dt):
        fx, fy, pressure, depth, gy = s.carrier_move(p, dt)
        t = p.team
        dg = math.hypot(CX - p.x, gy - p.y)
        if depth > 5 and dg < 100 and p.recv_t > 0.12:
            rate = 0.5 + max(0, 88 - dg) / 16
            if p.recv_t < 0.45 and dg < 75: rate += 5
            if random.random() < rate * dt:
                ch = random.uniform(0, 1) if dg > 55 else random.uniform(0, 0.45)
                s.do_shoot(p, random.uniform(-1, 1), 0, ch, onetimer=p.recv_t < 0.45)
                return
        if pressure < 17 and random.random() < 2.4 * dt:
            q = s.pick_pass_target(p, fx, fy) or s.pick_pass_target(p, -fy, fx) or s.pick_pass_target(p, fy, -fx)
            if q: s.do_pass(p, 0, 0, target=q)
        elif s.u(t, p.y) < 200 and random.random() < 0.3 * dt:
            q = s.pick_pass_target(p, fx, fy)
            if q and s.lane_block(p, q) == 0: s.do_pass(p, 0, 0, target=q)

    def carrier_move(s, p, dt):
        """Le porteur monte vers l'enclave en évitant les adversaires (sans décider de tirer ou passer)."""
        t = p.team
        end = s.attack_end[t]
        gy = goal_y(end)
        ii = into(end)
        depth = (p.y - gy) * ii         # distance devant la ligne de but adverse
        if depth < 12:
            tx, ty = CX + (34 if p.x > CX else -34), gy + ii * 24
        else:
            tx, ty = CX + clamp((p.x - CX) * 0.5, -22, 22), gy + ii * 30
        fx, fy, dist = norm(tx - p.x, ty - p.y)
        ax = ay = 0.0
        pressure = 99.0
        for q in s.team[1 - t]:
            if q.goalie: continue
            dx, dy = q.x - p.x, q.y - p.y
            d = math.hypot(dx, dy)
            pressure = min(pressure, d)
            if d < 42 and d > 1e-3:
                ahead = (dx * fx + dy * fy) / d
                if ahead > -0.2:
                    w = (42 - d) / 42
                    side = dx * (-fy) + dy * fx
                    sg = -1 if side > 0 else 1
                    ax += -fy * sg * w * 1.6
                    ay += fx * sg * w * 1.6
        ux, uy, _ = norm(fx + ax, fy + ay)
        v = s.maxspd(p)
        s.steer(p, ux * v, uy * v, dt)
        return fx, fy, pressure, depth, gy

    def ai_goalie(s, g, dt):
        own = s.own_end(g.team)
        gy = goal_y(own)
        ii = into(own)
        pk = s.puck
        px_, py_ = pk.x, pk.y
        dx, dy = px_ - CX, py_ - gy
        if dy * ii < 2:
            tx, ty = CX + (NET_HW - 2) * (1 if dx > 0 else -1), gy + ii * 4
        else:
            nx, ny, d = norm(dx, dy)
            out = clamp(4 + d * 0.06, 5, 11)
            tx, ty = CX + nx * out, gy + ny * out
            tx = clamp(tx, CX - NET_HW - 2, CX + NET_HW + 2)
            if (ty - gy) * ii < 4: ty = gy + ii * 4
            if pk.owner is None and pk.shot and pk.vy * ii < 0 and abs(pk.vy) > 1:
                tl = (gy + ii * 5 - pk.y) / pk.vy
                if 0 < tl < 0.6:
                    xi = pk.x + pk.vx * tl
                    tx = clamp(lerp(tx, xi, 0.75), CX - NET_HW - 3, CX + NET_HW + 3)
        s.goto(g, tx, ty, 1.0, dt)

    # ---------------------------------------------------------- caméra
    def update_cam(s, dt):
        pk = s.puck
        mode = s.cfg['cam']
        o = pk.owner
        px_, py_ = (o.x, o.y) if o is not None else (pk.x, pk.y)
        tgt = s.cam_tgt
        if mode == 'side':
            # caméra télé, à la FIFA : de côté, les filets à gauche et à droite, elle glisse avec le jeu
            s.cam_tgt = s.cam_yaw = math.pi / 2
            z = s.app.zoom()
            halfw = s.app.sw / 2 / (FS * z / D0)
            follow = clamp((z - 1) * 2.4, 0, 0.85)       # zoomé : on ne voit plus toute la largeur, on suit la rondelle
            tx = lerp(52 + (px_ - CX) * 0.2, px_ - 18, follow)
            vy = o.vy * 0.3 if o is not None else pk.vy * 0.15
            ty = clamp(py_ + vy, halfw - 30, RL - halfw + 30)
            k = min(1.0, 4.5 * dt)
            s.cam_x += (tx - s.cam_x) * k
            s.cam_y += (ty - s.cam_y) * k
            return
        if mode == 'zone':
            # pivote seulement quand la rondelle franchit une ligne bleue (entrée de zone)
            if py_ < BL_TOP - 2: tgt = 0.0
            elif py_ > BL_BOT + 2: tgt = math.pi
        else:
            tgt = 0.0
        s.cam_tgt = tgt
        d = angdiff(s.cam_yaw, tgt)
        if abs(d) > math.pi - 1e-3: d = abs(d)
        if abs(d) < 0.002: s.cam_yaw = tgt
        else: s.cam_yaw += math.copysign(min(abs(d), (1.2 + abs(d) * 4.2) * dt), d)
        fx, fy = math.sin(s.cam_yaw), -math.cos(s.cam_yaw)
        tx = CX + (px_ - CX) * 0.45
        ty = py_ + pk.vy * 0.06 * (1 if o is None else 0)
        # ne pas montrer trop de gradins derrière le filet du fond
        pr = (tx - CX) * fx + (ty - RL / 2) * fy
        lim = RL / 2 - 112
        if pr > lim:
            tx -= fx * (pr - lim)
            ty -= fy * (pr - lim)
        k = min(1.0, 5.5 * dt)
        s.cam_x += (tx - s.cam_x) * k
        s.cam_y += (ty - s.cam_y) * k

    # ---------------------------------------------------------- rendu
    def render(s, surf):
        app = s.app
        sw = app.sw
        sh = s.shake
        jx, jy = (random.uniform(-sh, sh), random.uniform(-sh, sh)) if sh > 0 else (0, 0)
        z = round(app.zoom() * (1 + s.zk) * 50) / 50
        v = View(s.cam_yaw, s.cam_x + jx * 0.6, s.cam_y + jy * 0.6, sw, z)
        s.view = v
        app.draw_floor(surf, v)
        app.draw_walls(surf, v)
        pk = s.puck
        items = []
        # ombres et anneaux de contrôle
        for (dx_, dy_, r_) in s.decals:           # taches de sang au sol
            pr = v.proj(dx_, dy_)
            if pr is None: continue
            w = r_ * pr[2] * 1.3
            pygame.draw.ellipse(surf, (150, 18, 22), (pr[0] - w, pr[1] - w * 0.4, 2 * w, w * 0.8))
            pygame.draw.ellipse(surf, (96, 10, 14), (pr[0] - w * 0.5, pr[1] - w * 0.2, w, w * 0.4))
        s.draw_fx_ground(surf, v)
        for p in s.pl:
            if p.out: continue
            pr = v.proj(p.x, p.y)
            if pr is None: continue
            x, y, sc, fw = pr
            w = (p.r * 2.6) * sc
            if p.hover and not p.goalie and p.ko_t <= 0:
                gl = mix(TEAMS[s.ti[p.team]]['c1'], (160, 250, 255), 0.5)
                fl = 0.85 + 0.15 * math.sin(s.time * 30 + p.idx)
                pygame.draw.ellipse(surf, shade(gl, 0.55), (x - w * 0.6 * fl, y - w * 0.22, w * 1.2 * fl, w * 0.44))
                pygame.draw.ellipse(surf, gl, (x - w * 0.35, y - w * 0.12, w * 0.7, w * 0.24))
            else:
                pygame.draw.ellipse(surf, (46, 46, 52), (x - w / 2, y - w * 0.18, w, w * 0.36))
            for t in (0, 1):
                if s.ctrl[t] is p and s.humans[t] is not None and s.state != 'over':
                    col = s.ctrl_color(t)
                    rw, rh = w + 6 * Q, w * 0.5 + 4 * Q
                    pygame.draw.ellipse(surf, (16, 16, 26), (x - rw / 2 - 2, y - rh / 2 - 2, rw + 4, rh + 4), Q + 3)
                    pygame.draw.ellipse(surf, col, (x - rw / 2, y - rh / 2, rw, rh), Q)
            items.append((fw, 0, p, pr))
        for e in (0, 1):
            pr = v.proj(CX, goal_y(e) - into(e) * 3)
            if pr: items.append((pr[3], 1, e, pr))
        prp = v.proj(pk.x, pk.y)
        if prp: items.append((prp[3] - 0.5, 2, pk, prp))
        items.sort(key=lambda it: -it[0])
        for fw, kind, obj, pr in items:
            if kind == 0: s.draw_player(surf, v, obj, pr)
            elif kind == 1: app.draw_net(surf, v, obj)
            else: s.draw_puck(surf, v, pr)
        for pt in s.parts:                        # éclaboussures en vol
            pr = v.proj(pt[0], pt[1])
            if pr is None: continue
            r_ = max(3, int(pr[2] * 1.2))
            pygame.draw.rect(surf, (210, 24, 28), (pr[0] - r_ / 2, pr[1] - pt[2] * pr[2] - r_ / 2, r_, r_))
        s.draw_fx_air(surf, v)
        app.draw_rails(surf, v)
        if s.state == 'goal' and s.st < 3.2 and int(s.st * 6) % 2 == 0:     # pulsation rouge du but
            if getattr(s, '_red', None) is None or s._red.get_width() != sw:
                s._red = pygame.Surface((sw, SH), pygame.SRCALPHA)
                s._red.fill((255, 30, 20, 34))
            surf.blit(s._red, (0, 0))
        s.draw_hud(surf)

    def draw_player(s, surf, v, p, pr):
        app = s.app
        x, y, sc, fw = pr
        d, sx, sy = v.screen_dir(p.face)
        moving = math.hypot(p.vx, p.vy) > 14
        frame = 0 if not moving else 1 + int(p.anim) % 2
        kit = s.kits[p.team]
        q = round(sc / S_MID * p.size * 10) / 10
        if p.stun > 0:
            img = app.sprite(('down', p.team, p.idx, d in (1, 2, 3), q), lambda: s.fallen(kit, d in (1, 2, 3)), q)
        elif p.goalie:
            img = app.sprite(('g', p.team, d, frame if moving else 0, q), lambda: s.goalie_img(kit, d, frame if moving else 0), q)
        else:
            img = app.sprite(('s', p.team, p.idx if d in (0, 1, 7) else -1, d, frame, q), lambda: s.skater_img(kit, d, frame, p.num), q)
        # bâton
        stick_front = sy > -0.2
        sk = 13.0 if p.poke_t > 0 else 9.0
        if p.stun <= 0 and not p.goalie and not (s.state == 'goal' and s.goal_info is not None and p.team == s.goal_info[0]):
            if not stick_front: s.draw_stick(surf, v, p, sc, k=sk)
        lift = 0.0
        cele = s.state == 'goal' and s.goal_info is not None and p.team == s.goal_info[0] and not p.goalie and p.stun <= 0
        if cele: lift = abs(math.sin(s.time * 7 + p.idx * 1.3)) * 9 * Q * q
        elif moving and p.stun <= 0 and not p.goalie: lift = abs(math.sin(p.anim * math.pi)) * 1.1 * Q * q
        surf.blit(img, (int(x - img.get_width() / 2), int(y - img.get_height() + 2 * Q * sc / S_MID - lift)))
        if cele:     # bâton levé
            hx_, hy_ = x + 4 * Q * q, y - img.get_height() * 0.55 - lift
            pygame.draw.line(surf, (24, 18, 14), (hx_, hy_), (hx_ + 5 * Q * q, hy_ - 20 * Q * q), max(3, int(sc * 0.4)) + 2)
            pygame.draw.line(surf, (150, 104, 60), (hx_, hy_), (hx_ + 5 * Q * q, hy_ - 20 * Q * q), max(2, int(sc * 0.4)))
        if p.stun <= 0 and not cele:
            if not p.goalie and stick_front: s.draw_stick(surf, v, p, sc, k=sk)
            if p.goalie:
                s.draw_stick(surf, v, p, sc, k=7, hz=3)
        if p.strike_t > 0 and p.weapon: s.draw_swing(surf, v, p)
        if not p.goalie and 0 < p.hp < p.maxhp and p.ko_t <= 0:
            bw = int(15 * Q * q)
            by_ = y - img.get_height() - Q
            pygame.draw.rect(surf, (16, 16, 26), (x - bw / 2 - 1, by_ - 1, bw + 2, Q + 3))
            pygame.draw.rect(surf, mix((230, 40, 30), (80, 220, 80), p.hp / p.maxhp), (x - bw / 2, by_, bw * p.hp / p.maxhp, Q + 1))
        if p.poison > 0 and p.ko_t <= 0 and int(s.time * 6) % 2:
            pygame.draw.circle(surf, (120, 240, 90), (int(x + 6 * Q * q), int(y - img.get_height() * 0.8)), max(2, Q))
        # repère du joueur contrôlé
        for t in (0, 1):
            if s.ctrl[t] is p and s.humans[t] is not None and s.state != 'over':
                col = s.ctrl_color(t)
                ty = y - img.get_height() - 3 * Q
                tri = [(x - 3 * Q, ty - 4 * Q), (x + 3 * Q, ty - 4 * Q), (x, ty)]
                pygame.draw.polygon(surf, (16, 16, 26), tri, 0)
                pygame.draw.polygon(surf, col, [(x - 3 * Q + 2, ty - 4 * Q + 1), (x + 3 * Q - 2, ty - 4 * Q + 1), (x, ty - 2)])
                if p.charge >= 0:
                    w = 18 * Q
                    pygame.draw.rect(surf, (20, 20, 30), (x - w / 2 - 2, ty - 9 * Q, w + 4, 4 * Q))
                    pygame.draw.rect(surf, mix((80, 220, 80), (240, 60, 40), p.charge), (x - w / 2, ty - 9 * Q + 2, w * p.charge, 4 * Q - 4))

    def draw_fx_ground(s, surf, v):
        for f in s.fx:
            k = f[0]
            if k not in ('ring', 'glow'): continue
            pr = v.proj(f[1], f[2])
            if pr is None: continue
            t = 1 - f[7] / f[8]
            if k == 'ring':
                r = f[10] * (0.3 + t) * pr[2]
                pygame.draw.ellipse(surf, mix(f[9], (60, 60, 66), t), (pr[0] - r, pr[1] - r * 0.4, 2 * r, r * 0.8), max(1, int(Q * 2 * (1 - t)) + 1))
            else:
                r = (1.6 - t) * pr[2]
                pygame.draw.ellipse(surf, shade(f[9], 1 - t * 0.6), (pr[0] - r, pr[1] - r * 0.35, 2 * r, r * 0.7))
        # traînée de la rondelle
        pts = []
        for (x_, y_, z_) in s.trail:
            pr = v.proj(x_, y_)
            if pr: pts.append((pr[0], pr[1] - z_ * pr[2], pr[2]))
        for i in range(1, len(pts)):
            a, b = pts[i - 1], pts[i]
            pygame.draw.line(surf, mix((90, 70, 40), (255, 220, 130), i / len(pts)), a[:2], b[:2], max(1, int(b[2] * 0.4 * i / len(pts) * 2)))

    def draw_fx_air(s, surf, v):
        app = s.app
        ov = None
        for f in s.fx:
            k = f[0]
            if k in ('ring', 'glow'): continue
            pr = v.proj(f[1], f[2])
            if pr is None: continue
            x, y, sc = pr[0], pr[1] - f[3] * pr[2], pr[2]
            t = 1 - f[7] / f[8]
            if k == 'spark':
                w = max(2, int(sc * 0.55))
                tail = (x - f[4] * 0.02 * sc, y - (f[5] * 0.0 - f[6] * 0.02) * sc)
                pygame.draw.line(surf, shade(f[9], 0.7), tail, (x, y), w)
                pygame.draw.rect(surf, lighten(f[9], 0.4), (x - w / 2, y - w / 2, w, w))
            elif k == 'smoke':
                if ov is None: ov = pygame.Surface((app.sw, SH), pygame.SRCALPHA)
                r = int(f[10] * sc)
                pygame.draw.circle(ov, f[9] + (int(90 * (1 - t)),), (int(x), int(y)), max(2, r))
            elif k == 'text':
                img = app.font_m.render(f[11], True, f[9])
                sh_ = app.font_m.render(f[11], True, (12, 10, 10))
                kz = 1.0 + 0.6 * max(0.0, 0.25 - t) * 4
                if kz > 1.01:
                    img = pygame.transform.smoothscale(img, (int(img.get_width() * kz), int(img.get_height() * kz)))
                    sh_ = pygame.transform.smoothscale(sh_, img.get_size())
                if t > 0.6:
                    img.set_alpha(int(255 * (1 - t) / 0.4))
                    sh_.set_alpha(int(255 * (1 - t) / 0.4))
                surf.blit(sh_, (x - img.get_width() / 2 + 2, y - img.get_height() / 2 + 2))
                surf.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2))
            elif k == 'bolt':
                ref = f[12]
                if ref.out: continue
                h = 18 * sc / S_MID * Q
                pts = [(x + random.uniform(-6, 6) * Q, y - h * i_ / 5) for i_ in range(6)]
                pygame.draw.lines(surf, (200, 240, 255), False, pts, 2)
                pts = [(x + random.uniform(-7, 7) * Q, y - h * i_ / 5) for i_ in range(6)]
                pygame.draw.lines(surf, (110, 190, 255), False, pts, 1)
            elif k == 'flash':
                r = max(2, int(sc * 1.2 * (1 - t)))
                pygame.draw.circle(surf, (255, 255, 240), (int(x), int(y)), r)
                pygame.draw.line(surf, (255, 255, 255), (x - 3 * r, y), (x + 3 * r, y), 1)
                pygame.draw.line(surf, (255, 255, 255), (x, y - 3 * r), (x, y + 3 * r), 1)
            elif k == 'skull':
                r = int(4.5 * sc)
                al = 1 - max(0.0, t - 0.6) / 0.4
                sk_ = pygame.Surface((3 * r, 3 * r), pygame.SRCALPHA)
                c0 = (236, 230, 216)
                pygame.draw.circle(sk_, c0, (int(1.5 * r), int(1.3 * r)), r)
                pygame.draw.rect(sk_, c0, (int(0.9 * r), int(1.8 * r), int(1.2 * r), int(0.8 * r)))
                for ex in (1.05, 1.95):
                    pygame.draw.circle(sk_, (30, 20, 20), (int(ex * r), int(1.3 * r)), max(2, int(r * 0.32)))
                for tx in (1.1, 1.5, 1.9):
                    pygame.draw.line(sk_, (30, 20, 20), (int(tx * r), int(2.15 * r)), (int(tx * r), int(2.55 * r)), max(1, r // 6))
                sk_.set_alpha(int(255 * al))
                surf.blit(sk_, (x - 1.5 * r, y - 1.5 * r))
        if ov is not None: surf.blit(ov, (0, 0))
        # gyrophare au-dessus du filet après un but
        if s.state == 'goal' and s.puck.in_net is not None:
            e = s.puck.in_net
            pr = v.proj(CX, goal_y(e) - into(e) * NET_D * 0.6)
            if pr:
                x, y = pr[0], pr[1] - (CROSSBAR + 5) * pr[2]
                r = max(3, int(pr[2] * 2.2))
                on = int(s.st * 8) % 2 == 0
                pygame.draw.rect(surf, (40, 40, 44), (x - r, y + r * 0.6, 2 * r, r * 0.8))
                pygame.draw.circle(surf, (255, 60, 40) if on else (120, 20, 16), (int(x), int(y)), r)
                if on:
                    a0 = s.st * 9
                    for k_ in range(2):
                        a = a0 + k_ * math.pi
                        pygame.draw.line(surf, (255, 120, 80), (x, y), (x + math.cos(a) * r * 9, y + math.sin(a) * r * 3), max(2, r // 2))

    def draw_swing(s, surf, v, p):
        """Arc du coup d'arme : l'arme balaie de -60° à +60° autour de la direction du coup."""
        W = WEAPONS[p.weapon]
        prog = 1 - p.strike_t / 0.26
        base = math.atan2(p.sdy, p.sdx)
        reach = W['reach'] * 0.85
        pts = []
        for k_ in range(5):
            a = base - 1.05 + 2.1 * clamp(prog - k_ * 0.07, 0, 1)
            tx, ty = p.x + math.cos(a) * reach, p.y + math.sin(a) * reach
            pr = v.proj(tx, ty)
            if pr: pts.append((pr[0], pr[1] - 7 * pr[2]))
        hp = v.proj(p.x + p.sdx * 2, p.y + p.sdy * 2)
        if not hp or not pts: return
        hand = (hp[0], hp[1] - 9 * hp[2])
        wd = max(3, int(hp[2] * 1.0))
        col = W['col']
        if len(pts) > 1:
            trail = pygame.Surface((v.sw, SH), pygame.SRCALPHA)
            pygame.draw.lines(trail, col + (110,), False, pts, wd + 2)
            surf.blit(trail, (0, 0))
        if W.get('glow') or W.get('shock'):
            pygame.draw.line(surf, lighten(col, 0.5), hand, pts[0], wd + 4)
        pygame.draw.line(surf, (16, 16, 20), hand, pts[0], wd + 2)
        pygame.draw.line(surf, col, hand, pts[0], wd)
        if W.get('shock') and int(s.time * 30) % 2:
            pygame.draw.circle(surf, (200, 240, 255), (int(pts[0][0]), int(pts[0][1])), wd + 2)

    def ctrl_color(s, t):
        """Rouge pour le joueur 1, cyan pour le joueur 2."""
        return (240, 36, 36) if t == 0 or s.humans[0] is None else (60, 230, 255)

    def draw_stick(s, surf, v, p, sc, k=9.0, hz=7.0):
        c, sn = math.cos(p.face), math.sin(p.face)
        hx, hy = p.x + c * 2 - sn * 2.5, p.y + sn * 2 + c * 2.5
        bx, by = s.blade(p, k)
        a = v.proj(hx, hy)
        b = v.proj(bx, by)
        e = v.proj(bx - sn * 2.6, by + c * 2.6)
        if not a or not b or not e: return
        wd = max(2, int(sc * 0.4))
        top = (a[0], a[1] - hz * a[2])
        pygame.draw.line(surf, (24, 18, 14), top, (b[0], b[1]), wd + 2)
        pygame.draw.line(surf, (150, 104, 60), top, (b[0], b[1]), wd)
        pygame.draw.line(surf, (24, 24, 30), (b[0], b[1]), (e[0], e[1]), wd + 2)
        pygame.draw.line(surf, (236, 236, 240), lerp_pt(b, e, 0.3), lerp_pt(b, e, 0.8), max(1, wd - 1))

    def draw_puck(s, surf, v, pr):  # noqa
        pk = s.puck
        x, y, sc, fw = pr
        w = max(3 * Q, int(sc * 2.4))
        h = max(2 * Q, int(w * 0.55))
        pygame.draw.ellipse(surf, (40, 40, 46), (x - w / 2, y - h / 2 + Q, w, h))
        yz = y - pk.z * sc
        pygame.draw.ellipse(surf, (14, 14, 18), (x - w / 2 - 2, yz - h / 2 - Q - 2, w + 4, h + 6))
        pygame.draw.ellipse(surf, (214, 214, 222), (x - w / 2, yz - h / 2 - Q, w, h + 2))
        pygame.draw.ellipse(surf, (255, 200, 80), (x - w / 4, yz - h / 4 - Q, w / 2, h / 2 + 1))

    def skater_img(s, kit, d, frame, num):
        if d <= 4: return skater_sprite(kit, d, frame, num if d in (0, 1) else None)
        return pygame.transform.flip(skater_sprite(kit, 8 - d, frame, num if d == 7 else None), True, False) if d != 7 else \
            pygame.transform.flip(skater_sprite(kit, 1, frame, None), True, False)

    def goalie_img(s, kit, d, frame):
        base = {0: 0, 1: 0, 2: 2, 3: 4, 4: 4, 5: 4, 6: 2, 7: 0}[d]
        img = goalie_sprite(kit, base, frame)
        return pygame.transform.flip(img, True, False) if d in (5, 6, 7) else img

    def fallen(s, kit, right):
        img = pygame.transform.rotate(skater_sprite(kit, 2, 0), -90 if right else 90)
        return img

    def draw_hud(s, surf):
        app = s.app
        sw = app.sw
        fs, fm = app.font_s, app.font_m
        T0, T1 = TEAMS[s.ti[0]], TEAMS[s.ti[1]]
        # tableau
        x0, y0, h = 5 * Q, 4 * Q, 16 * Q
        per = app.tr('ot') if s.period > 3 else app.tr('per')(s.period)
        cl = max(0, int(math.ceil(s.clock)))
        cells = [(T0['ab'], s.kits[0]['j'], (235, 235, 245)), (str(s.score[0]), None, (255, 230, 90)),
                 (T1['ab'], s.kits[1]['j'], (235, 235, 245)), (str(s.score[1]), None, (255, 230, 90)),
                 ('%s %d:%02d' % (per, cl // 60, cl % 60), None, (200, 220, 255))]
        widths = [fs.size(t)[0] + (9 * Q if c else 5 * Q) for t, c, _ in cells]
        W = sum(widths) + 4 * Q
        pygame.draw.rect(surf, (12, 14, 22), (x0, y0, W, h), border_radius=2 * Q)
        pygame.draw.rect(surf, (90, 100, 130), (x0, y0, W, h), 2, border_radius=2 * Q)
        x = x0 + 3 * Q
        for (t, c, col), wd in zip(cells, widths):
            if c:
                pygame.draw.rect(surf, c, (x, y0 + 3 * Q, 3 * Q, h - 6 * Q))
                pygame.draw.rect(surf, (16, 16, 26), (x, y0 + 3 * Q, 3 * Q, h - 6 * Q), 1)
                app.text(surf, t, fs, (x + 5 * Q, y0 + h / 2), col, anchor='midleft')
            else:
                app.text(surf, t, fs, (x + 1 * Q, y0 + h / 2), col, anchor='midleft')
            x += wd
        if s.cfg['radar']: s.draw_radar(surf)
        if s.msg_t > 0 and s.msg:
            if s.msg == 'goal':
                k = s.msg_t
                col = (255, 220, 40) if int(k * 8) % 2 else (255, 255, 255)
                el = 3.2 - k
                kz = 1.0 + 0.9 * math.exp(-el * 4) + 0.06 * math.sin(el * 10)
                img = app.font_b.render(app.tr('goal'), True, col)
                sh_ = app.font_b.render(app.tr('goal'), True, (12, 10, 10))
                size_ = (int(img.get_width() * kz), int(img.get_height() * kz))
                img, sh_ = pygame.transform.smoothscale(img, size_), pygame.transform.smoothscale(sh_, size_)
                for dx_, dy_ in ((3, 3), (-3, 3), (3, -3), (-3, -3)):
                    surf.blit(sh_, (sw / 2 - size_[0] / 2 + dx_, 62 * Q - size_[1] / 2 + dy_))
                surf.blit(img, (sw / 2 - size_[0] / 2, 62 * Q - size_[1] / 2))
                g = s.goal_info
                if g and g[1] is not None:
                    line = '%s  #%d %s' % (TEAMS[s.ti[g[0]]]['ab'], g[1].num, g[1].name)
                    app.text(surf, line, fm, (sw / 2, 90 * Q), (255, 255, 255), center=True, shadow=True)
                    if g[2]:
                        app.text(surf, app.tr('ast').format(', '.join(q.name for q in g[2])), fs, (sw / 2, 104 * Q),
                                 (220, 230, 255), center=True, shadow=True)
            else:
                app.text(surf, app.tr(s.msg), fm if s.msg != 'ko' else app.font_b, (sw / 2, 70 * Q),
                         (255, 255, 255) if s.msg != 'ko' else (240, 60, 50), center=True, shadow=True)
                if s.msg == 'ko' and s.ko_name is not None:
                    q_ = s.ko_name
                    app.text(surf, '%s  #%d %s' % (TEAMS[s.ti[q_.team]]['ab'], q_.num, q_.name), fm, (sw / 2, 96 * Q), (255, 255, 255), center=True, shadow=True)
        if s.sub is not None:
            q_ = s.sub[0]
            app.text(surf, app.tr('back_in').format('#%d %s' % (q_.num, q_.name)), fs, (sw / 2, SH - 14 * Q), (200, 230, 255), center=True, shadow=True)

    def draw_radar(s, surf):
        sw = s.app.sw
        side = abs(math.sin(s.cam_tgt)) > 0.7
        w, h = (64 * Q, 27 * Q) if side else (26 * Q, 60 * Q)
        x0, y0 = sw - w - 5 * Q, 4 * Q
        flip = abs(angdiff(s.cam_yaw, 0)) > math.pi / 2
        pygame.draw.rect(surf, (14, 16, 26), (x0 - 2, y0 - 2, w + 4, h + 4), border_radius=6 * Q + 2)
        pygame.draw.rect(surf, (92, 92, 98), (x0, y0, w, h), border_radius=6 * Q)
        def m(x, y):
            if side: return x0 + y / RL * w, y0 + (RW - x) / RW * h
            if flip: x, y = RW - x, RL - y
            return x0 + x / RW * w, y0 + y / RL * h
        for yy, c in ((BL_TOP, (40, 80, 200)), (BL_BOT, (40, 80, 200)), (RL / 2, (206, 40, 48)), (GL_TOP, (206, 40, 48)), (GL_BOT, (206, 40, 48))):
            pygame.draw.line(surf, c, m(0 if yy not in (GL_TOP, GL_BOT) else 14, yy), m(RW if yy not in (GL_TOP, GL_BOT) else RW - 14, yy), 2)
        d = 2 * Q
        for p in s.pl:
            if p.out: continue
            x, y = m(p.x, p.y)
            pygame.draw.rect(surf, (16, 16, 26), (x - d, y - d, 2 * d, 2 * d))
            pygame.draw.rect(surf, s.kits[p.team]['j'], (x - d + 1, y - d + 1, 2 * d - 2, 2 * d - 2))
            if s.ctrl[p.team] is p and s.humans[p.team] is not None:
                pygame.draw.rect(surf, s.ctrl_color(p.team), (x - d - 3, y - d - 3, 2 * d + 6, 2 * d + 6), 2)
        x, y = m(s.puck.x, s.puck.y)
        pygame.draw.circle(surf, (240, 240, 245), (int(x), int(y)), Q)


# ============================================================== APPLICATION ET ÉCRANS
class App:
    def __init__(s, headless=False, size=(1280, 720)):
        s.headless = headless
        if not headless:
            try: pygame.mixer.pre_init(22050, -16, 1, 512)
            except Exception: pass
        if ANDROID: os.environ['SDL_ACCELEROMETER_AS_JOYSTICK'] = '0'
        pygame.init()
        s.cfg = load_cfg()
        s.fullscreen = ANDROID
        s.size = size
        s.make_window()
        s.font_s = pygame.font.Font(None, 16 * Q)
        s.font_l = pygame.font.Font(None, 19 * Q)      # rangées de menu
        s.font_m = pygame.font.Font(None, 21 * Q)
        s.font_b = pygame.font.Font(None, 44 * Q)
        s.font_t = pygame.font.Font(None, 60 * Q)
        s._voff = {}
        s.clock = pygame.time.Clock()
        s.audio = Audio(s.cfg)
        s.pads = [Pad(), Pad()]
        s.joys = {}
        s.touch = {}
        s.gestures = []
        s.touch_on = ANDROID
        s.mode2p = False
        s.spr = {}
        s.perim = build_perimeter()
        s.ad_spans = [(CR + 2, 0, CX - 2, 0, 0, -1), (CX + 2, 0, RW - CR - 2, 0, 0, -1),
                      (CR + 2, RL, CX - 2, RL, 0, 1), (CX + 2, RL, RW - CR - 2, RL, 0, 1)]
        for x, nx in ((RW, 1), (0, -1)):
            for y0, y1 in ((CR + 6, 118), (128, 192), (208, 272), (282, RL - CR - 6)):
                s.ad_spans.append((x, y0, x, y1, nx, 0))
        s.ads = s.make_ads()
        s.set_rink(None)
        s.loading()
        s.audio.build()
        s.audio.build_music()
        s.scene = Title(s)

    def make_window(s):
        """Fenêtre à taille logique (largeur x 224) agrandie par SDL (SCALED) : la souris et le tactile
        arrivent directement en coordonnées du jeu. La largeur suit le format de l'écran, côté long
        compris comme la largeur (Android donne parfois la taille en portrait)."""
        s.scaled = False
        if s.headless:
            s.screen = pygame.display.set_mode(s.size)
            s.resize()
            return
        try:
            if ANDROID:
                w, h = pygame.display.set_mode((0, 0), pygame.FULLSCREEN).get_size()
            else:
                w, h = pygame.display.get_desktop_sizes()[0]
            asp = max(w, h) / max(1, min(w, h))
        except Exception:
            asp = 16 / 9
        s.sw = int(clamp(round(SH * asp), SW_MIN, SW_MAX))
        try:
            flags = pygame.SCALED | (pygame.FULLSCREEN if ANDROID else pygame.RESIZABLE)
            s.screen = pygame.display.set_mode((s.sw, SH), flags)
            s.surf = s.screen
            s.scaled = True
        except Exception:
            s.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if ANDROID else pygame.display.set_mode(s.size, pygame.RESIZABLE)
            s.resize()
        pygame.display.set_caption('Lancer Frappé : Sous-Monde')
        if ANDROID: pygame.mouse.set_visible(False)

    def resize(s):
        if getattr(s, 'scaled', False): return
        W, H = s.screen.get_size()
        s.sw = int(clamp(round(SH * W / max(1, H)), SW_MIN, SW_MAX))
        s.surf = pygame.Surface((s.sw, SH))

    def loading(s):
        if s.headless: return
        s.surf.fill((10, 12, 20))
        s.text(s.surf, 'LANCER FRAPPÉ', s.font_b, (s.sw / 2, SH / 2 - 10 * Q), (255, 255, 255), center=True)
        s.text(s.surf, '...', s.font_m, (s.sw / 2, SH / 2 + 22 * Q), (160, 180, 220), center=True)
        s.present()

    def simple(s): return s.cfg['ctrl'] == 'simple'
    def speed(s): return (0.7, 0.85 if ANDROID else 1.0, 1.15)[s.cfg['speed']]
    def zoom(s): return (1.0, 1.25, 1.5)[s.cfg['zoom']]

    def take_gestures(s):
        g, s.gestures = s.gestures, []
        return g

    def tr(s, k):
        return TXT[s.cfg['lang']].get(k, k)

    def voff(s, font):
        """Décalage vertical entre le centre de l'image du texte et le centre visuel des majuscules."""
        k = id(font)
        if k not in s._voff:
            img = font.render('ÉH', True, (255, 255, 255))
            r = font.render('H', True, (255, 255, 255)).get_bounding_rect()
            s._voff[k] = r.centery - img.get_height() / 2
        return s._voff[k]

    def text(s, surf, t, font, pos, col, center=False, shadow=False, right=False, anchor=None):
        """anchor : None (coin haut-gauche), 'center', 'midleft', 'midright' ; les ancres « mid » centrent
        verticalement sur les majuscules, pas sur la boîte de la police."""
        img = font.render(t, True, col)
        x, y = pos
        if center: anchor = 'center'
        if anchor:
            y -= img.get_height() / 2 + s.voff(font)
            if anchor == 'center': x -= img.get_width() / 2
            elif anchor == 'midright': x -= img.get_width()
        elif right: x -= img.get_width()
        if shadow:
            sh = font.render(t, True, (10, 10, 16))
            o = Q - 1
            for dx, dy in ((o, o), (-o, o), (o, -o), (-o, -o), (0, o + 1)):
                surf.blit(sh, (x + dx, y + dy))
        surf.blit(img, (x, y))
        return img.get_width()

    def make_ads(s):
        out = []
        f = pygame.font.Font(None, 16 * Q)
        for t, bg, fg in ADS:
            img = f.render(t, True, fg, bg)
            a = pygame.Surface((max(60 * Q, img.get_width() + 10 * Q), 12 * Q))
            a.fill(bg)
            pygame.draw.rect(a, shade(bg, 0.7), (0, 0, a.get_width(), a.get_height()), 2)
            a.blit(img, ((a.get_width() - img.get_width()) // 2, (a.get_height() - img.get_height()) // 2 + 2))
            out.append(a)
        return out

    def set_rink(s, logo):
        s.tex = build_rink(logo, s.cfg['cam'] == 'side').convert()
        s._rink_key = (logo, s.cfg['cam'] == 'side')
        s.rot = {0: (s.tex, s.tex.get_width() / 2, s.tex.get_height() / 2)}
        for a in (90, 180):
            r = pygame.transform.rotate(s.tex, a)
            s.rot[a] = (r, r.get_width() / 2, r.get_height() / 2)
        s.rot_last = None

    def sprite(s, key, maker, q):
        img = s.spr.get(key)
        if img is None:
            bkey = key[:-1] + (None,)
            base = s.spr.get(bkey)
            if base is None:
                base = s.spr[bkey] = maker()
            img = pygame.transform.scale(base, (max(1, round(base.get_width() * q)), max(1, round(base.get_height() * q))))
            s.spr[key] = img
        return img

    # ---------------------------------------------------------- sol, bandes, filets
    def draw_floor(s, dst, v):
        dst.fill((26, 28, 40))
        deg = math.degrees(v.yaw) % 360
        dq = round(deg) % 360
        if dq in s.rot: rs = s.rot[dq]
        else:
            if s.rot_last and s.rot_last[0] == dq: rs = s.rot_last[1]
            else:
                r = pygame.transform.rotate(s.tex, dq)
                rs = (r, r.get_width() / 2, r.get_height() / 2)
                s.rot_last = (dq, rs)
        rot, rcx, rcy = rs
        a = math.radians(dq)
        tx, ty = (v.px + PX - TW / 2) * TQ, (v.py + PY - TH / 2) * TQ
        c, sn = math.cos(a), math.sin(a)
        prx = rcx + tx * c + ty * sn
        pry = rcy - tx * sn + ty * c
        W, H = rot.get_size()
        cx = v.cx
        scale = pygame.transform.scale
        blit = dst.blit
        for (a0, n, fwt, fwb, sc) in v.bands:
            iy0 = int(pry - fwt * TQ)
            iy1 = int(pry - fwb * TQ)
            if iy1 <= iy0: iy1 = iy0 + 1
            if iy0 < 0 or iy1 > H: continue
            half = cx / sc * TQ
            x0 = prx - half
            cx0 = max(0, int(x0))
            cx1 = min(W, int(prx + half) + 1)
            if cx1 - cx0 < 1: continue
            sub = rot.subsurface((cx0, iy0, cx1 - cx0, iy1 - iy0))
            dx0 = (cx0 - x0) * sc / TQ
            dw = (cx1 - cx0) * sc / TQ
            blit(scale(sub, (max(1, int(dw) + 1), n)), (int(dx0), a0))

    def draw_walls(s, dst, v):
        s._rails = []
        for (ax, ay, bx, by, nx, ny) in s.perim:
            mx, my = (ax + bx) / 2, (ay + by) / 2
            inner = (v.px - mx) * nx + (v.py - my) * ny < 0
            pa = v.proj(ax, ay)
            pb = v.proj(bx, by)
            if not pa or not pb: continue
            if not inner:
                s._rails.append((pa, pb))
                continue
            if max(pa[0], pb[0]) < -4 * Q or min(pa[0], pb[0]) > v.sw + 4 * Q: continue
            lit = 0.82 + 0.18 * abs(ny)
            seg_i = int((ax + ay) / 5)
            haz = (214, 176, 36) if seg_i % 2 == 0 else (30, 28, 26)
            for (z0, z1, col) in ((0, 1.3, (52, 50, 50)), (1.3, WALL_H - 1.2, (112, 96, 84)), (WALL_H - 1.2, WALL_H, haz)):
                c = shade(col, lit)
                pygame.draw.polygon(dst, c, [(pa[0], pa[1] - z0 * pa[2]), (pb[0], pb[1] - z0 * pb[2]),
                                             (pb[0], pb[1] - z1 * pb[2]), (pa[0], pa[1] - z1 * pa[2])])
            pygame.draw.circle(dst, (150, 140, 124), (int(pa[0]), int(pa[1] - 2.2 * pa[2])), max(1, int(pa[2] * 0.4)))
            # clôture au-dessus de la bande
            FH = WALL_H + 9
            ta, tb = (pa[0], pa[1] - WALL_H * pa[2]), (pb[0], pb[1] - WALL_H * pb[2])
            fa, fb = (pa[0], pa[1] - FH * pa[2]), (pb[0], pb[1] - FH * pb[2])
            pygame.draw.line(dst, (96, 100, 108), ta, fb, 1)
            pygame.draw.line(dst, (96, 100, 108), fa, tb, 1)
            pygame.draw.line(dst, (70, 72, 78), fa, fb, 2)
            if seg_i % 4 == 0: pygame.draw.line(dst, (58, 58, 64), ta, fa, max(2, int(pa[2] * 0.6)))
        # publicités sur les bandes du fond
        for i, (ax, ay, bx, by, nx, ny) in enumerate(s.ad_spans):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if (v.px - mx) * nx + (v.py - my) * ny >= 0: continue     # on voit l'endos de la bande
            ad = s.ads[i % len(s.ads)]
            pa = v.proj(ax, ay)
            pb = v.proj(bx, by)
            if not pa or not pb: continue
            if pb[0] < pa[0]: pa, pb = pb, pa
            L_ = math.hypot(bx - ax, by - ay)
            if pb[0] - pa[0] >= max(6 * Q, 0.55 * L_ * (pa[2] + pb[2]) / 2):     # pas de pub vue de profil
                sc = (pa[2] + pb[2]) / 2
                h = (WALL_H - 2.6) * sc
                yb = (pa[1] + pb[1]) / 2 - 1.5 * sc
                img = pygame.transform.scale(ad, (int(pb[0] - pa[0]), max(1, int(h))))
                dst.blit(img, (pa[0], yb - h))

    def draw_rails(s, dst, v):
        for pa, pb in getattr(s, '_rails', []):
            pygame.draw.line(dst, (190, 160, 40), (pa[0], pa[1] - WALL_H * pa[2]), (pb[0], pb[1] - WALL_H * pb[2]), 2 * Q)

    def draw_net(s, dst, v, e):
        gy = goal_y(e)
        ii = into(e)
        P = lambda x, y: v.proj(x, y)
        ml, mr = P(CX - NET_HW, gy), P(CX + NET_HW, gy)
        bl, br = P(CX - NET_HW + 1.5, gy - ii * NET_D), P(CX + NET_HW - 1.5, gy - ii * NET_D)
        if not (ml and mr and bl and br): return
        up = lambda p, z: (p[0], p[1] - z * p[2])
        MLt, MRt, BLt, BRt = up(ml, CROSSBAR), up(mr, CROSSBAR), up(bl, 4.5), up(br, 4.5)
        ML, MR, BL, BR = up(ml, 0), up(mr, 0), up(bl, 0), up(br, 0)
        mesh = (150, 158, 178)
        L = lambda a, b, c=mesh, w=1: pygame.draw.line(dst, c, a, b, w)
        lp = lambda a, b, t: (lerp(a[0], b[0], t), lerp(a[1], b[1], t))
        for k in range(6):
            t = k / 5
            L(lp(BL, BR, t), lp(BLt, BRt, t))                    # fond
            L(lp(MLt, MRt, t), lp(BLt, BRt, t))                  # toit
        for k in range(4):
            t = k / 3
            L(lp(ML, BL, t), lp(MLt, BLt, t))                    # côtés
            L(lp(MR, BR, t), lp(MRt, BRt, t))
            L(lp(BL, BLt, t), lp(BR, BRt, t))
            L(lp(ML, MLt, t), lp(BL, BLt, t))
            L(lp(MR, MRt, t), lp(BR, BRt, t))
        red = (214, 34, 40)
        w = max(3, int(ml[2] * 0.55))
        L(ML, BL, red, 2)
        L(BL, BR, red, 2)
        L(BR, MR, red, 2)
        for a, b in ((ML, MLt), (MR, MRt), (MLt, MRt)):
            L(a, b, (90, 14, 18), w + 2)
            L(a, b, red, w)

    # ---------------------------------------------------------- entrées
    def add_joy(s, j):
        try:
            # Android expose l'accéléromètre comme une manette : on l'ignore
            if 'accel' in j.get_name().lower() or (ANDROID and j.get_numbuttons() == 0 and j.get_numaxes() >= 3): return
            s.joys[j.get_instance_id()] = j
        except Exception:
            pass

    def real_event(s, e):
        """Filtre : manettes qui ne sont pas de vraies manettes (accéléromètre) et clics souris
        qu'Android fabrique à partir du tactile (déjà traités comme touchers)."""
        if e.type in (pygame.JOYAXISMOTION, pygame.JOYHATMOTION, pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            return getattr(e, 'instance_id', None) in s.joys
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            return not ANDROID and not getattr(e, 'touch', False)
        return True

    def joy_state(s, j):
        try:
            ax = j.get_axis(0) if j.get_numaxes() > 0 else 0
            ay = j.get_axis(1) if j.get_numaxes() > 1 else 0
            if j.get_numhats() > 0:
                hx, hy = j.get_hat(0)
                if hx or hy: ax, ay = hx, -hy
            b = lambda i: j.get_numbuttons() > i and j.get_button(i)
            rt = j.get_numaxes() > 5 and j.get_axis(5) > 0.4
            lt = j.get_numaxes() > 4 and j.get_axis(4) > 0.4
            return ax, ay, bool(b(0)), bool(b(1) or b(2) or rt), bool(b(7)), bool(b(4) or b(5) or lt), bool(b(3))
        except Exception:
            return 0, 0, False, False, False, False, False

    def read_pads(s):
        keys = pygame.key.get_pressed()
        K = pygame
        s.back_t = max(0.0, getattr(s, 'back_t', 0.0) - 1 / FPS)
        def axis(neg, pos):
            return (1 if any(keys[k] for k in pos) else 0) - (1 if any(keys[k] for k in neg) else 0)
        st = keys[K.K_RETURN] or keys[K.K_ESCAPE] or keys[K.K_p] or s.back_t > 0
        if s.mode2p:
            k1 = (axis([K.K_a], [K.K_d]), axis([K.K_w], [K.K_s]), keys[K.K_f], keys[K.K_g], st, keys[K.K_r], keys[K.K_t])
            k2 = (axis([K.K_LEFT], [K.K_RIGHT]), axis([K.K_UP], [K.K_DOWN]), keys[K.K_PERIOD] or keys[K.K_KP1],
                  keys[K.K_SLASH] or keys[K.K_KP2], False, keys[K.K_COMMA] or keys[K.K_KP3], keys[K.K_SEMICOLON] or keys[K.K_KP4])
        else:
            k1 = (axis([K.K_LEFT, K.K_a], [K.K_RIGHT, K.K_d]), axis([K.K_UP, K.K_w], [K.K_DOWN, K.K_s]),
                  keys[K.K_z] or keys[K.K_j], keys[K.K_x] or keys[K.K_k] or keys[K.K_SPACE], st,
                  keys[K.K_c] or keys[K.K_l] or keys[K.K_LSHIFT], keys[K.K_v] or keys[K.K_i])
            k2 = (0, 0, False, False, False, False, False)
        src = [list(k1), list(k2)]
        js = list(s.joys.values())
        for i, j in enumerate(js[:2]):
            ax, ay, a, b, stt, c, dd = s.joy_state(j)
            tgt = src[i if s.mode2p else 0]
            if abs(ax) > 0.25 or abs(ay) > 0.25: tgt[0], tgt[1] = ax, ay
            tgt[2] = tgt[2] or a
            tgt[3] = tgt[3] or b
            tgt[4] = tgt[4] or stt
            tgt[5] = tgt[5] or c
            tgt[6] = tgt[6] or dd
        if s.touch_on:
            tx, ty, ta, tb, tp, tc, td = s.touch_state()
            t = src[0]
            if tx or ty: t[0], t[1] = tx, ty
            t[2] = t[2] or ta
            t[3] = t[3] or tb
            t[4] = t[4] or tp
            t[5] = t[5] or tc
            t[6] = t[6] or td
        for i in (0, 1):
            x, y, a, b, stt, c, dd = src[i]
            m = math.hypot(x, y)
            if m > 1: x, y = x / m, y / m
            s.pads[i].set(x, y, bool(a), bool(b), bool(stt), bool(c), bool(dd))

    # tactile ---------------------------------------------------
    def tpos(s, e):
        return e.x * s.sw, e.y * SH

    def touch_btns(s):
        sw = s.sw
        return {'b': (sw - 34 * Q, SH - 58 * Q, 22 * Q), 'a': (sw - 82 * Q, SH - 30 * Q, 19 * Q), 'c': (sw - 96 * Q, SH - 80 * Q, 15 * Q), 'd': (sw - 40 * Q, SH - 106 * Q, 16 * Q),
                'pause': (sw - 88 * Q, 16 * Q, 11 * Q)}

    def touch_event(s, e):
        x, y = s.tpos(e)
        if s.simple() and isinstance(s.scene, MatchScene) and not s.scene.paused:
            now = pygame.time.get_ticks() / 1000
            if e.type == pygame.FINGERDOWN:
                s.touch_on = True
                bx, by, r = s.touch_btns()['pause']
                role = 'pause' if math.hypot(x - bx, y - by) < r + 9 * Q else '?'
                s.touch[e.finger_id] = [role, x, y, x, y, now]
            elif e.type == pygame.FINGERMOTION and e.finger_id in s.touch:
                t = s.touch[e.finger_id]
                t[3], t[4] = x, y
                if t[0] == '?' and math.hypot(x - t[1], y - t[2]) > 10 * Q:
                    t[0] = 'stick' if t[1] < s.sw * 0.4 else 'swipe'
            elif e.type == pygame.FINGERUP:
                t = s.touch.pop(e.finger_id, None)
                if t is None: return
                if t[0] == '?' and now - t[5] < 0.45: s.gestures.append(('tap', t[3], t[4]))
                elif t[0] == 'swipe':
                    dx, dy = t[3] - t[1], t[4] - t[2]
                    s.gestures.append(('swipe', dx, dy, math.hypot(dx, dy)))
            return
        if e.type == pygame.FINGERDOWN:
            s.touch_on = True
            role = None
            for k, (bx, by, r) in s.touch_btns().items():
                if math.hypot(x - bx, y - by) < r + 9 * Q: role = k
            if role is None:
                role = 'stick' if x < s.sw * 0.5 else ('b' if x > s.sw - 60 * Q else 'a')
            s.touch[e.finger_id] = [role, x, y, x, y, 0]
        elif e.type == pygame.FINGERMOTION and e.finger_id in s.touch:
            s.touch[e.finger_id][3:5] = [x, y]
        elif e.type == pygame.FINGERUP:
            s.touch.pop(e.finger_id, None)

    def touch_state(s):
        x = y = 0.0
        a = b = p = c = d = False
        for t in s.touch.values():
            role, ox, oy, cx, cy = t[:5]
            if role == 'stick':
                dx, dy = (cx - ox) / (20 * Q), (cy - oy) / (20 * Q)
                m = math.hypot(dx, dy)
                if m > 1: dx, dy = dx / m, dy / m
                x, y = dx, dy
            elif role == 'a': a = True
            elif role == 'b': b = True
            elif role == 'pause': p = True
            elif role == 'c': c = True
            elif role == 'd': d = True
        return x, y, a, b, p, c, d

    def draw_touch(s, surf):
        if not s.touch_on: return
        if s.simple():
            ov = pygame.Surface((s.sw, SH), pygame.SRCALPHA)
            bx, by, r = s.touch_btns()['pause']
            held = {t[0] for t in s.touch.values()}
            pygame.draw.circle(ov, (255, 255, 255, 120 if 'pause' in held else 55), (int(bx), int(by)), r)
            pygame.draw.circle(ov, (255, 255, 255, 160), (int(bx), int(by)), r, 2)
            for t in s.touch.values():
                if t[0] == 'stick':
                    pygame.draw.circle(ov, (255, 255, 255, 50), (int(t[1]), int(t[2])), 22 * Q)
                    pygame.draw.circle(ov, (255, 255, 255, 120), (int(t[1]), int(t[2])), 22 * Q, 2)
                    pygame.draw.circle(ov, (255, 255, 255, 140), (int(t[3]), int(t[4])), 9 * Q)
                elif t[0] == 'swipe':
                    pygame.draw.line(ov, (255, 230, 90, 170), (t[1], t[2]), (t[3], t[4]), 3 * Q)
                    pygame.draw.circle(ov, (255, 230, 90, 170), (int(t[3]), int(t[4])), 4 * Q)
            surf.blit(ov, (0, 0))
            s.text(surf, 'II', s.font_s, (bx, by), (20, 20, 30), center=True)
            m = getattr(s.scene, 'm', None)
            if m is not None and (m.time < 25 or m.state == 'faceoff'):
                lines = s.tr('ghelp')
                w = max(s.font_s.size(l)[0] for l in lines) + 16 * Q
                band = pygame.Surface((w, (len(lines) * 13 + 6) * Q), pygame.SRCALPHA)
                pygame.draw.rect(band, (8, 12, 28, 170), band.get_rect(), border_radius=4 * Q)
                by0 = SH - band.get_height() - 4 * Q
                surf.blit(band, (s.sw / 2 - w / 2, by0))
                for i, line in enumerate(lines):
                    s.text(surf, line, s.font_s, (s.sw / 2, by0 + (9.5 + i * 13) * Q), (255, 255, 255), center=True, shadow=True)
            return
        ov = pygame.Surface((s.sw, SH), pygame.SRCALPHA)
        held = {t[0] for t in s.touch.values()}
        fr = s.cfg['lang'] == 'fr'
        m = getattr(s.scene, 'm', None)
        attack = m is not None and m.puck.owner is not None and m.puck.owner.team == 0
        if attack: lab = {'a': 'PASSE' if fr else 'PASS', 'b': 'TIR' if fr else 'SHOOT'}
        else: lab = {'a': 'POKE', 'b': 'PLAQUE' if fr else 'CHECK'}
        lab.update(c='CHANGE' if fr else 'SWITCH', d='FRAPPE' if fr else 'STRIKE', pause='II')
        for k, (bx, by, r) in s.touch_btns().items():
            pygame.draw.circle(ov, (255, 255, 255, 120 if k in held else 55), (int(bx), int(by)), r)
            pygame.draw.circle(ov, (255, 255, 255, 160), (int(bx), int(by)), r, 2)
        for t in s.touch.values():
            if t[0] == 'stick':
                pygame.draw.circle(ov, (255, 255, 255, 50), (int(t[1]), int(t[2])), 22 * Q)
                pygame.draw.circle(ov, (255, 255, 255, 120), (int(t[1]), int(t[2])), 22 * Q, 2)
                pygame.draw.circle(ov, (255, 255, 255, 140), (int(t[3]), int(t[4])), 9 * Q)
        surf.blit(ov, (0, 0))
        for k, (bx, by, r) in s.touch_btns().items():
            s.text(surf, lab[k], s.font_s, (bx, by), (20, 20, 30), center=True)

    # ---------------------------------------------------------- boucle
    def present(s):
        if s.headless: return
        if s.surf is not s.screen:
            pygame.transform.scale(s.surf, s.screen.get_size(), s.screen)
        pygame.display.flip()

    def run(s):
        acc = 0.0
        while True:
            dt = min(0.1, s.clock.tick(FPS) / 1000)
            evs = []
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN and e.key == getattr(pygame, 'K_AC_BACK', -1):
                    e = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode='', scancode=0)
                    s.back_t = 0.25
                if e.type == pygame.QUIT:
                    save_cfg(s.cfg)
                    pygame.quit()
                    return
                if e.type in (pygame.VIDEORESIZE, getattr(pygame, 'WINDOWSIZECHANGED', -1)):
                    s.resize()
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11 and not ANDROID:
                    if s.scaled:
                        try: pygame.display.toggle_fullscreen()
                        except Exception: pass
                    else:
                        s.fullscreen = not s.fullscreen
                        s.make_window()
                elif e.type == getattr(pygame, 'JOYDEVICEADDED', -1):
                    s.add_joy(pygame.joystick.Joystick(e.device_index))
                elif e.type == getattr(pygame, 'JOYDEVICEREMOVED', -1):
                    s.joys.pop(e.instance_id, None)
                elif e.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
                    s.touch_event(e)
                    if e.type == pygame.FINGERDOWN: s.touch_on = True
                evs.append(e)
            s.read_pads()
            s.scene.events(evs)
            acc += dt
            n = 0
            while acc >= 1 / FPS and n < 4:
                s.scene.update(1 / FPS)
                acc -= 1 / FPS
                n += 1
            if n == 4: acc = 0.0
            s.scene.draw(s.surf)
            s.present()


# ---------------------------------------------------------- menus
class Menu:
    """Liste d'items ; chaque item : (clé, libellé, valeur affichée ou None)."""
    def __init__(s, app):
        s.app = app
        s.sel = 0
        s.t = 0.0
        s.rects = []

    def items(s): return []
    def act(s, k, d): pass
    def back(s): pass

    def events(s, evs):
        app = s.app
        it = s.items()
        for e in evs:
            d = None
            if not app.real_event(e): continue
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w): s.sel = (s.sel - 1) % len(it); app.audio.play('blip')
                elif e.key in (pygame.K_DOWN, pygame.K_s): s.sel = (s.sel + 1) % len(it); app.audio.play('blip')
                elif e.key in (pygame.K_LEFT, pygame.K_a): d = -1
                elif e.key in (pygame.K_RIGHT, pygame.K_d): d = 1
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_j, pygame.K_KP_ENTER): d = 0
                elif e.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE): s.back()
            elif e.type == pygame.JOYHATMOTION:
                hx, hy = e.value
                if hy: s.sel = (s.sel - hy) % len(it); app.audio.play('blip')
                elif hx: d = hx
            elif e.type == pygame.JOYAXISMOTION and e.axis in (0, 1):
                key = (e.instance_id, e.axis)
                prev = getattr(s, '_ax', {}).get(key, 0)
                cur = 0 if abs(e.value) < 0.6 else (1 if e.value > 0 else -1)
                s._ax = getattr(s, '_ax', {})
                s._ax[key] = cur
                if cur and cur != prev:
                    if e.axis == 1: s.sel = (s.sel + cur) % len(it); app.audio.play('blip')
                    else: d = cur
            elif e.type == pygame.JOYBUTTONDOWN:
                if e.button == 0: d = 0
                elif e.button == 1: s.back()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and not getattr(e, 'touch', False):
                d = s.click(*s.mpos(e.pos))
            elif e.type == pygame.FINGERDOWN:
                d = s.click(e.x * app.sw, e.y * SH)
            if d is not None and it:
                k = it[s.sel][0]
                s.act(k, d)

    def mpos(s, pos):
        W, H = s.app.screen.get_size()
        return pos[0] * s.app.sw / W, pos[1] * SH / H

    def click(s, x, y):
        for i, r in enumerate(s.rects):
            if r.collidepoint(x, y):
                s.sel = i
                if x < r.x + r.w * 0.28 and s.items()[i][2] is not None: return -1
                return 1 if s.items()[i][2] is not None else 0
        return None

    def update(s, dt): s.t += dt

    def draw_list(s, surf, y0, gap, w):
        """Rangées de menu (coordonnées en pixels fins) : y0 = haut de la première rangée."""
        app = s.app
        s.rects = []
        it = s.items()
        rh = gap - 3 * Q
        pad = 8 * Q
        panel = pygame.Rect(0, 0, w + 12 * Q, gap * len(it) + 9 * Q)
        panel.midtop = (app.sw / 2, y0 - 6 * Q)
        bg = pygame.Surface(panel.size, pygame.SRCALPHA)
        pygame.draw.rect(bg, (8, 12, 28, 190), bg.get_rect(), border_radius=4 * Q)
        pygame.draw.rect(bg, (90, 110, 160, 200), bg.get_rect(), 2, border_radius=4 * Q)
        surf.blit(bg, panel.topleft)
        f = app.font_l if gap >= 20 * Q else app.font_s
        for i, (k, lab, val) in enumerate(it):
            r = pygame.Rect(0, 0, w, rh)
            r.midtop = (app.sw / 2, y0 + i * gap)
            s.rects.append(r)
            on = i == s.sel
            if on:
                pygame.draw.rect(surf, (28, 44, 92), r, border_radius=3 * Q)
                pygame.draw.rect(surf, (255, 220, 40), r, 2, border_radius=3 * Q)
            col = (255, 230, 90) if on else (225, 230, 245)
            cy = r.centery
            if val is None:
                app.text(surf, lab, f, (r.centerx, cy), col, anchor='center', shadow=True)
            else:
                app.text(surf, lab, f, (r.x + pad, cy), col, anchor='midleft', shadow=True)
                if on or app.touch_on:
                    aw = f.size('>')[0]
                    app.text(surf, '>', f, (r.right - pad, cy), col, anchor='midright', shadow=True)
                    vx = r.right - pad - aw - 5 * Q
                    vw = app.text(surf, val, f, (vx, cy), col, anchor='midright', shadow=True)
                    app.text(surf, '<', f, (vx - vw - 5 * Q, cy), col, anchor='midright', shadow=True)
                else:
                    app.text(surf, val, f, (r.right - pad, cy), col, anchor='midright', shadow=True)

    def list_w(s, frac, cap):
        return int(min(s.app.sw * frac, cap * Q))

    def backdrop(s, surf):
        app = s.app
        v = View(math.pi / 2, 52, RL / 2, app.sw)
        app.draw_floor(surf, v)
        app.draw_walls(surf, v)
        for e in (0, 1):
            app.draw_net(surf, v, e)
        if getattr(s, '_shade', None) is None or s._shade.get_width() != app.sw:
            s._shade = pygame.Surface((app.sw, SH), pygame.SRCALPHA)
            s._shade.fill((8, 10, 24, 135))
            top = 34 * Q
            for y in range(top):     # bandeau sombre en haut : les titres ne se perdent pas sur les pubs
                pygame.draw.line(s._shade, (8, 10, 24, int(135 + 100 * (1 - y / top))), (0, y), (app.sw, y))
        surf.blit(s._shade, (0, 0))


class Title(Menu):
    def __init__(s, app):
        super().__init__(app)
        app.audio.play_music('menu')
        if getattr(app, '_logo', None) is not None:
            app._logo = None
            app.set_rink(None)

    def items(s):
        tr = s.app.tr
        return [('p1', tr('play1'), None), ('p2', tr('play2'), None), ('demo', tr('demo'), None),
                ('set', tr('settings'), None), ('quit', tr('quit'), None)]

    def act(s, k, d):
        app = s.app
        if d != 0: return
        app.audio.play('ok')
        if k == 'p1': app.scene = Setup(app, 1)
        elif k == 'p2': app.scene = Setup(app, 2)
        elif k == 'demo': app.scene = Setup(app, 0)
        elif k == 'set': app.scene = Settings(app, s)
        elif k == 'quit':
            save_cfg(app.cfg)
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    def back(s): pass

    def draw(s, surf):
        app = s.app
        s.backdrop(surf)
        y = 38 * Q
        key = ('title', app.cfg['lang'], app.sw)
        if getattr(app, '_title', (None,))[0] != key:
            img = title_plate(app)
            if img.get_width() > app.sw * 0.96:
                k_ = app.sw * 0.96 / img.get_width()
                img = pygame.transform.smoothscale(img, (int(img.get_width() * k_), int(img.get_height() * k_)))
            app._title = (key, img)
        img = app._title[1]
        surf.blit(img, (app.sw / 2 - img.get_width() / 2, y - img.get_height() / 2))
        app.text(surf, app.tr('sub'), app.font_m, (app.sw / 2, y + img.get_height() / 2 + 6 * Q), (226, 200, 150), center=True, shadow=True)
        s.draw_list(surf, 94 * Q, 21 * Q, s.list_w(0.6, 230))
        app.text(surf, 'v' + VERSION, app.font_s, (app.sw - 5 * Q, SH - 7 * Q), (140, 150, 180), anchor='midright', shadow=True)


class Setup(Menu):
    def __init__(s, app, mode):
        super().__init__(app)
        s.mode = mode        # 1 = contre l'ordi, 2 = deux joueurs, 0 = démo

    def items(s):
        app = s.app
        c = app.cfg
        tr = app.tr
        T = lambda i: '%s %s' % (TEAMS[i]['city'], TEAMS[i]['name'])
        it = [('home', tr('home'), T(c['home'])), ('away', tr('away'), T(c['away'])),
              ('plen', tr('plen'), tr('minutes').format(c['plen']))]
        if s.mode == 1: it.append(('diff', tr('diff'), tr(('easy', 'normal', 'hard')[c['diff']])))
        if s.mode in (1, 2): it.append(('gear', tr('loadout'), None))
        it += [('go', tr('start'), None), ('back', tr('back'), None)]
        return it

    def act(s, k, d):
        app = s.app
        c = app.cfg
        n = len(TEAMS)
        if k in ('home', 'away'):
            dd = d or 1
            o = 'away' if k == 'home' else 'home'
            v = (c[k] + dd) % n
            if v == c[o]: v = (v + dd) % n
            c[k] = v
            app.audio.play('blip')
        elif k == 'plen':
            opts = [1, 2, 3, 5, 10]
            i = opts.index(c['plen']) if c['plen'] in opts else 2
            c['plen'] = opts[(i + (d or 1)) % len(opts)]
            app.audio.play('blip')
        elif k == 'diff':
            c['diff'] = (c['diff'] + (d or 1)) % 3
            app.audio.play('blip')
        elif k == 'gear' and d == 0:
            app.audio.play('ok')
            app.scene = Loadout(app, s)
        elif k == 'go' and d == 0:
            save_cfg(c)
            app.audio.play('ok')
            humans = [0, None] if s.mode == 1 else [0, 1] if s.mode == 2 else [None, None]
            app.scene = MatchScene(app, c['home'], c['away'], humans, c['plen'], c['diff'] if s.mode == 1 else 1, demo=s.mode == 0)
        elif k == 'back' and d == 0:
            s.back()

    def back(s):
        save_cfg(s.app.cfg)
        s.app.scene = Title(s.app)

    def draw(s, surf):
        app = s.app
        s.backdrop(surf)
        tr = app.tr
        ttl = {1: tr('play1'), 2: tr('play2'), 0: tr('demo')}[s.mode]
        app.text(surf, ttl, app.font_m, (app.sw / 2, 13 * Q), (255, 214, 40), center=True, shadow=True)
        # aperçu des chandails
        for i, k in enumerate(('home', 'away')):
            ti = app.cfg[k]
            kit = make_kit(TEAMS[ti], i == 1)
            key = ('prev', ti, i)
            img = app.spr.get(key)
            if img is None:
                b = skater_sprite(kit, 4, 0)
                img = app.spr[key] = pygame.transform.scale(b, (int(b.get_width() * 1.45), int(b.get_height() * 1.45)))
            sg = -1 if i == 0 else 1
            x = app.sw / 2 + sg * 46 * Q
            surf.blit(img, (x - img.get_width() / 2, 22 * Q))
            lab = tr('you') if (s.mode == 1 and i == 0) else tr('cpu') if s.mode != 2 else tr('p1' if i == 0 else 'p2')
            tx = x + sg * (img.get_width() / 2 + 6 * Q)
            anc = 'midright' if i == 0 else 'midleft'
            app.text(surf, TEAMS[ti]['ab'], app.font_m, (tx, 34 * Q), (255, 255, 255), anchor=anc, shadow=True)
            app.text(surf, lab, app.font_s, (tx, 48 * Q), (255, 214, 40), anchor=anc, shadow=True)
        app.text(surf, 'VS', app.font_b, (app.sw / 2, 41 * Q), (255, 255, 255), center=True, shadow=True)
        s.draw_list(surf, 76 * Q, 21 * Q, s.list_w(0.78, 300))


class Loadout(Menu):
    """Vestiaire : une arme de la maison pour chacun des 5 patineurs (le gardien n'en porte pas)."""
    def __init__(s, app, parent):
        super().__init__(app)
        s.parent = parent
        s.side = 'home'

    def team(s): return s.app.cfg[s.side]

    def lo(s):
        T = TEAMS[s.team()]
        c = s.app.cfg.setdefault('loadout', {})
        cur = c.get(T['key'])
        if not cur or len(cur) != 5 or any(w not in WEAPONS for w in cur):
            cur = c[T['key']] = default_loadout(s.team())
        return cur

    def items(s):
        app = s.app
        tr = app.tr
        lang = app.cfg['lang']
        T = TEAMS[s.team()]
        lo = s.lo()
        it = []
        if s.parent.mode == 2: it.append(('side', tr('side'), '%s %s' % (T['city'], T['name'])))
        for i, (role, num, name, _) in enumerate(team_roster(s.team())[:5]):
            it.append(('w%d' % i, '%s  #%d %s' % (ROLE_FR[role] if lang == 'fr' else role, num, name), WEAPONS[lo[i]][lang]))
        it.append(('back', tr('back'), None))
        return it

    def act(s, k, d):
        if k == 'side': s.side = 'away' if s.side == 'home' else 'home'
        elif k.startswith('w'):
            i = int(k[1:])
            lo = s.lo()
            opts = TEAMS[s.team()]['melee']
            j = opts.index(lo[i]) if lo[i] in opts else -1
            lo[i] = opts[(j + (d or 1)) % len(opts)]
        elif k == 'back' and d == 0: return s.back()
        else: return
        s.app.audio.play('blip')

    def back(s):
        save_cfg(s.app.cfg)
        s.app.scene = s.parent

    def draw(s, surf):
        app = s.app
        s.backdrop(surf)
        T = TEAMS[s.team()]
        fr = app.cfg['lang'] == 'fr'
        app.text(surf, '%s : %s %s' % (app.tr('loadout'), T['city'].upper(), T['name'].upper()), app.font_m, (app.sw / 2, 14 * Q),
                 (255, 214, 40), center=True, shadow=True)
        s.draw_list(surf, 34 * Q, 21 * Q, s.list_w(0.8, 330))
        k = s.items()[s.sel][0]
        if k.startswith('w'):
            W = WEAPONS[s.lo()[int(k[1:])]]
            spd = ('RAPIDE' if fr else 'FAST') if W['cd'] < 0.65 else ('LENTE' if fr else 'SLOW') if W['cd'] > 0.95 else ('MOYENNE' if fr else 'MEDIUM')
            line = ('DÉGÂTS %d-%d   PORTÉE %d   CADENCE %s' if fr else 'DAMAGE %d-%d   REACH %d   SPEED %s') % (W['dmg'][0], W['dmg'][1], W['reach'], spd)
            extra = []
            if W.get('shock'): extra.append('décharge : sonne longtemps' if fr else 'shock: long stun')
            if W.get('poison'): extra.append('toxique : ralentit' if fr else 'toxic: slows')
            if W.get('glow'): extra.append('énergétique' if fr else 'power weapon')
            if W['kb'] >= 100: extra.append('envoie valser' if fr else 'big knockback')
            app.text(surf, line, app.font_s, (app.sw / 2, SH - 22 * Q), (230, 235, 250), center=True, shadow=True)
            if extra: app.text(surf, '  ·  '.join(extra), app.font_s, (app.sw / 2, SH - 9 * Q), (180, 220, 255), center=True, shadow=True)


class Settings(Menu):
    def __init__(s, app, parent, in_match=False):
        super().__init__(app)
        s.parent = parent
        s.in_match = in_match

    def items(s):
        c = s.app.cfg
        tr = s.app.tr
        yn = lambda v: tr('on') if v else tr('off')
        return [('lang', tr('lang'), 'FRANÇAIS' if c['lang'] == 'fr' else 'ENGLISH'),
                ('music', tr('music'), yn(c['music'])), ('sfx', tr('sfx'), yn(c['sfx'])),
                ('cam', tr('cam'), tr({'side': 'cam_side', 'zone': 'cam_zone', 'fixed': 'cam_fixed'}[c['cam']])),
                ('ctrl', tr('ctrlmode'), tr('ctrl_simple') if c['ctrl'] == 'simple' else tr('ctrl_classic')),
                ('speed', tr('speed'), tr(('slow', 'normal', 'fast')[c['speed']])),
                ('zoom', tr('zoom'), ('100 %', '125 %', '150 %')[c['zoom']]),
                ('autosw', tr('autosw'), yn(c['autosw'])), ('radar', tr('radar'), yn(c['radar'])),
                ('back', tr('back'), None)]

    def act(s, k, d):
        app = s.app
        c = app.cfg
        if k == 'lang': c['lang'] = 'en' if c['lang'] == 'fr' else 'fr'
        elif k == 'cam':
            o = ['side', 'fixed', 'zone']
            c['cam'] = o[(o.index(c['cam']) + (d or 1)) % 3]
            if (getattr(app, '_logo', None), c['cam'] == 'side') != getattr(app, '_rink_key', None):
                app.set_rink(getattr(app, '_logo', None))
        elif k == 'ctrl': c['ctrl'] = 'classic' if c['ctrl'] == 'simple' else 'simple'
        elif k in ('speed', 'zoom'): c[k] = (c[k] + (d or 1)) % 3
        elif k in ('music', 'sfx', 'autosw', 'radar'):
            c[k] = not c[k]
            if k == 'music': app.audio.play_music('menu' if (c['music'] and not s.in_match) else None)
        elif k == 'back' and d == 0:
            return s.back()
        else: return
        app.audio.play('blip')

    def back(s):
        save_cfg(s.app.cfg)
        s.app.scene = s.parent

    def draw(s, surf):
        app = s.app
        if s.in_match:
            s.parent.draw(surf, overlay=False)
            dark = pygame.Surface((app.sw, SH), pygame.SRCALPHA)
            dark.fill((8, 10, 24, 170))
            surf.blit(dark, (0, 0))
        else:
            s.backdrop(surf)
        app.text(surf, app.tr('settings'), app.font_m, (app.sw / 2, 14 * Q), (255, 214, 40), center=True, shadow=True)
        s.draw_list(surf, 30 * Q, 17 * Q, s.list_w(0.78, 300))
        fr = app.cfg['lang'] == 'fr'
        if s.items()[s.sel][0] == 'ctrl':
            msg = (('Ton joueur patine seul, tu touches et glisses pour les actions' if fr else 'Your player skates by himself; tap and swipe for actions')
                   if app.cfg['ctrl'] == 'simple' else ('Stick et boutons à l\'écran' if fr else 'On-screen stick and buttons'))
        elif s.items()[s.sel][0] == 'speed':
            msg = 'Plus lent = plus de temps pour réagir' if fr else 'Slower = more time to react'
        elif s.items()[s.sel][0] == 'zoom':
            msg = 'Joueurs plus gros, on voit moins de glace' if fr else 'Bigger players, less ice in view'
        elif app.cfg['cam'] == 'zone':
            msg = ('La caméra pivote quand la rondelle franchit une ligne bleue' if fr
                   else 'Camera flips when the puck crosses a blue line')
        elif app.cfg['cam'] == 'side':
            msg = ('Vue de côté comme à la télé : les filets à gauche et à droite' if fr
                   else 'TV side view: the nets are left and right')
        else:
            msg = 'Vue verticale classique, sans pivot' if fr else 'Classic vertical view, no flip'
        app.text(surf, msg, app.font_s, (app.sw / 2, SH - 8 * Q), (180, 200, 235), center=True, shadow=True)


class MatchScene:
    def __init__(s, app, home, away, humans, plen, diff, demo=False):
        s.app = app
        app.mode2p = humans == [0, 1]
        app.set_rink(home)
        app._logo = home
        app.audio.play_music(None)
        s.m = Match(app, home, away, humans, plen, diff, demo)
        s.paused = False
        s.psel = 0
        s.prects = []
        s.t = 0.0
        app.audio.play('organ', 0.8)

    def pause_items(s):
        tr = s.app.tr
        return [('resume', tr('resume')), ('set', tr('settings')), ('quit', tr('quitm'))]

    def events(s, evs):
        app = s.app
        m = s.m
        pressed_start = any(p.est for p in app.pads)
        if s.paused:
            it = s.pause_items()
            d = None
            for e in evs:
                if not app.real_event(e): continue
                if e.type == pygame.KEYDOWN:
                    if e.key in (pygame.K_UP, pygame.K_w): s.psel = (s.psel - 1) % len(it)
                    elif e.key in (pygame.K_DOWN, pygame.K_s): s.psel = (s.psel + 1) % len(it)
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_j): d = s.psel
                    elif e.key == pygame.K_ESCAPE: d = 0
                elif e.type == pygame.JOYHATMOTION and e.value[1]: s.psel = (s.psel - e.value[1]) % len(it)
                elif e.type == pygame.JOYBUTTONDOWN:
                    if e.button == 0: d = s.psel
                    elif e.button in (1, 7): d = 0
                elif (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and not getattr(e, 'touch', False)) or e.type == pygame.FINGERDOWN:
                    if e.type == pygame.FINGERDOWN: x, y = e.x * app.sw, e.y * SH
                    else:
                        W, H = app.screen.get_size()
                        x, y = e.pos[0] * app.sw / W, e.pos[1] * SH / H
                    for i, r in enumerate(s.prects):
                        if r.collidepoint(x, y): d = i
            for p in app.pads: p.consume()
            if d is not None:
                k = it[d][0]
                app.audio.play('ok')
                if k == 'resume': s.paused = False
                elif k == 'set': app.scene = Settings(app, s, in_match=True)
                elif k == 'quit': app.scene = Title(app)
            return
        if m.state in ('pend', 'over'):
            go = any(p.ea or p.eb or p.est for p in app.pads) or any(
                e.type in (pygame.KEYDOWN, pygame.JOYBUTTONDOWN, pygame.FINGERDOWN, pygame.MOUSEBUTTONDOWN) and app.real_event(e) for e in evs)
            if m.demo and m.st > 5: go = True
            if go and m.st > 1.2:
                for p in app.pads: p.consume()
                if m.state == 'pend': m.next_period()
                else: app.scene = Title(app)
            return
        if m.state != 'play' and m.state != 'faceoff': app.gestures.clear()
        if pressed_start and not m.demo:
            s.paused = True
            s.psel = 0
            for p in app.pads: p.consume()
        elif pressed_start and m.demo:
            app.scene = Title(app)

    def update(s, dt):
        s.t += dt
        if not s.paused:
            k = 1.0
            if s.m.slow > 0:
                s.m.slow -= dt
                k = 0.3
            s.m.step(dt * s.app.speed() * k)

    def draw(s, surf, overlay=True):
        app = s.app
        m = s.m
        m.render(surf)
        if overlay and not s.paused and m.state not in ('pend', 'over'): app.draw_touch(surf)
        if not overlay: return
        if s.paused:
            dark = pygame.Surface((app.sw, SH), pygame.SRCALPHA)
            dark.fill((8, 10, 24, 170))
            surf.blit(dark, (0, 0))
            app.text(surf, app.tr('pause'), app.font_b, (app.sw / 2, 26 * Q), (255, 214, 40), center=True, shadow=True)
            s.prects = []
            w = int(min(app.sw * 0.5, 200 * Q))
            for i, (k, lab) in enumerate(s.pause_items()):
                r = pygame.Rect(0, 0, w, 18 * Q)
                r.midtop = (app.sw / 2, 50 * Q + i * 21 * Q)
                s.prects.append(r)
                on = i == s.psel
                pygame.draw.rect(surf, (28, 44, 92) if on else (12, 16, 34), r, border_radius=3 * Q)
                pygame.draw.rect(surf, (255, 220, 40) if on else (90, 110, 160), r, 2, border_radius=3 * Q)
                app.text(surf, lab, app.font_l, r.center, (255, 230, 90) if on else (225, 230, 245), center=True, shadow=True)
            for i, line in enumerate(app.tr('help')):
                app.text(surf, line, app.font_s, (app.sw / 2, 128 * Q + i * 15 * Q), (190, 205, 235), center=True, shadow=True)
        elif m.state in ('pend', 'over'):
            s.draw_summary(surf)

    def draw_summary(s, surf):
        app = s.app
        m = s.m
        tr = app.tr
        dark = pygame.Surface((app.sw, SH), pygame.SRCALPHA)
        dark.fill((8, 10, 24, 185))
        surf.blit(dark, (0, 0))
        if m.state == 'pend':
            ttl = tr('endp').format(tr('ordinal')(m.period)) if m.period <= 3 else tr('endot')
        else:
            if m.score[0] == m.score[1]: ttl = tr('tie')
            else: ttl = tr('finalot') if m.period > 3 else tr('final')
        cx = app.sw / 2
        app.text(surf, ttl, app.font_m, (cx, 14 * Q), (255, 214, 40), center=True, shadow=True)
        for i in (0, 1):
            T = TEAMS[m.ti[i]]
            x = cx + (-1 if i == 0 else 1) * 74 * Q
            pygame.draw.rect(surf, m.kits[i]['j'], (x - 34 * Q, 26 * Q, 68 * Q, 4 * Q), border_radius=Q)
            app.text(surf, T['city'].upper(), app.font_s, (x, 38 * Q), (230, 235, 250), center=True, shadow=True)
            app.text(surf, T['name'].upper(), app.font_s, (x, 50 * Q), (230, 235, 250), center=True, shadow=True)
            app.text(surf, str(m.score[i]), app.font_b, (x, 74 * Q), (255, 255, 255), center=True, shadow=True)
            app.text(surf, '%s %d' % (tr('shots'), m.sog[i]), app.font_s, (x, 96 * Q), (190, 210, 240), center=True, shadow=True)
            app.text(surf, '%s %d   %s %d' % (tr('hits'), m.hitc[i], tr('kos'), m.koc[i]), app.font_s, (x, 108 * Q), (190, 210, 240), center=True, shadow=True)
        app.text(surf, '-', app.font_b, (cx, 74 * Q), (200, 210, 230), center=True, shadow=True)
        if m.state == 'over' and m.result:
            app.text(surf, tr('stars'), app.font_m, (cx, 130 * Q), (255, 214, 40), center=True, shadow=True)
            for k, p in enumerate(m.result):
                st = '*' * (k + 1)
                info = ('%d B, %d P' % (p.g, p.a)) if not p.goalie else tr('saves').format(p.saves)
                if app.cfg['lang'] == 'en' and not p.goalie: info = '%d G, %d A' % (p.g, p.a)
                line = '%s  %s #%d %s — %s' % (st, TEAMS[m.ti[p.team]]['ab'], p.num, p.name, info)
                app.text(surf, line, app.font_s, (cx, 148 * Q + k * 14 * Q), (235, 240, 255), center=True, shadow=True)
        if m.st > 1.2 and int(s.t * 2) % 2:
            app.text(surf, tr('press'), app.font_s, (cx, SH - 10 * Q), (255, 255, 255), center=True, shadow=True)


def draw_emblem(n=64):
    """Emblème du Sous-Monde : crâne casqué aux yeux rouges sur un engrenage rouillé, bâtons croisés, rondelle.
    Dessiné en pixel art sur une grille de 64 (n = taille de la grille)."""
    S = pygame.Surface((64, 64), pygame.SRCALPHA)
    RUST, RUST2, IRON = (126, 70, 38), (84, 48, 30), (64, 62, 64)
    BONE, BONE2, DARK = (230, 220, 196), (176, 164, 140), (22, 18, 18)
    # engrenage
    for t in range(12):
        a = t * math.pi / 6
        cx, cy = 32 + math.cos(a) * 24, 30 + math.sin(a) * 24
        pygame.draw.polygon(S, RUST2, [(cx + math.cos(a + d) * 5, cy + math.sin(a + d) * 5) for d in (-1.2, -0.4, 0.4, 1.2)])
    pygame.draw.circle(S, RUST2, (32, 30), 24)
    pygame.draw.circle(S, RUST, (32, 30), 21)
    pygame.draw.circle(S, RUST2, (32, 30), 15, 2)
    for t in range(8):
        a = t * math.pi / 4 + 0.3
        S.set_at((int(32 + math.cos(a) * 18), int(30 + math.sin(a) * 18)), (190, 130, 70))
    # bâtons croisés
    for sg in (-1, 1):
        a, b = (32 - sg * 25, 4), (32 + sg * 13, 50)
        pygame.draw.line(S, DARK, a, b, 6)
        pygame.draw.line(S, (150, 100, 56), a, b, 4)
        pygame.draw.line(S, (110, 70, 40), (a[0] + sg * 2, a[1] + 1), (a[0] + sg * 6, a[1] + 15), 2)   # ruban
        pygame.draw.line(S, DARK, b, (b[0] + sg * 10, 52), 6)
        pygame.draw.line(S, (240, 240, 244), b, (b[0] + sg * 10, 52), 4)      # palette : tape blanc
        for t in (0.25, 0.55, 0.85):                                             # tours de tape
            x_ = b[0] + sg * 10 * t
            pygame.draw.line(S, (186, 186, 196), (x_, 50 + t * 2 - 1), (x_ + sg, 52 + t * 2 - 1), 1)
    # crâne
    pygame.draw.ellipse(S, DARK, (17, 12, 30, 30))
    pygame.draw.ellipse(S, BONE, (18, 13, 28, 28))
    pygame.draw.rect(S, DARK, (22, 34, 20, 11))
    pygame.draw.rect(S, BONE, (23, 34, 18, 10))
    pygame.draw.ellipse(S, BONE2, (36, 15, 9, 24))                                  # ombre
    pygame.draw.rect(S, BONE2, (37, 34, 4, 10))
    # casque de rivets rouillé
    pygame.draw.ellipse(S, DARK, (17, 11, 30, 15))
    pygame.draw.ellipse(S, IRON, (18, 12, 28, 13))
    pygame.draw.rect(S, IRON, (18, 19, 28, 4))
    pygame.draw.rect(S, DARK, (18, 22, 28, 1))
    pygame.draw.line(S, (110, 108, 112), (22, 14), (30, 13), 1)
    for x in (21, 26, 32, 38, 43): S.set_at((x, 21), (180, 170, 150))
    pygame.draw.line(S, DARK, (30, 12), (28, 18), 1)                                  # fissure
    # orbites et yeux rouges
    for ex in (23, 34):
        pygame.draw.ellipse(S, DARK, (ex, 25, 8, 7))
        pygame.draw.rect(S, (255, 40, 30), (ex + 3, 27, 3, 3))
        S.set_at((ex + 4, 27), (255, 210, 150))
    pygame.draw.polygon(S, DARK, [(31, 33), (33, 33), (32, 36)])                       # nez
    for x in range(25, 40, 3):                                                         # dents
        pygame.draw.line(S, DARK, (x, 38), (x, 43), 1)
    pygame.draw.line(S, DARK, (23, 39), (41, 39), 1)
    pygame.draw.line(S, DARK, (27, 30), (26, 41), 1)                                   # fêlure
    # rondelle
    pygame.draw.ellipse(S, DARK, (24, 50, 16, 8))
    pygame.draw.ellipse(S, (200, 200, 208), (25, 50, 14, 6))
    pygame.draw.ellipse(S, (255, 190, 70), (29, 51, 6, 3))
    return S if n == 64 else pygame.transform.scale(S, (n, n))


def make_logo(size=512):
    """Icône de l'application : l'emblème sur une plaque d'acier rivetée, bandes de danger en bas."""
    S = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.rect(S, (14, 12, 14), (0, 0, 64, 64), border_radius=12)
    pygame.draw.rect(S, (48, 44, 44), (2, 2, 60, 60), border_radius=10)
    for y in range(4, 60, 6):
        pygame.draw.line(S, (54, 50, 50), (4, y), (59, y))
    pygame.draw.rect(S, (156, 112, 48), (2, 2, 60, 60), 2, border_radius=10)
    for x, y in ((6, 6), (57, 6), (6, 57), (57, 57)):
        pygame.draw.circle(S, (170, 150, 120), (x, y), 2)
        S.set_at((x - 1, y - 1), (230, 220, 200))
    band = pygame.Surface((56, 5))
    band.fill((214, 176, 36))
    for x in range(-6, 60, 6):
        pygame.draw.polygon(band, (24, 22, 20), [(x, 5), (x + 3, 0), (x + 6, 0), (x + 3, 5)])
    S.blit(band, (4, 55))
    S.blit(draw_emblem(), (0, -2))
    return pygame.transform.scale(S, (size, size))


def title_plate(app):
    """Titre de l'écran d'accueil : lettres de laiton sur une plaque d'acier rivetée, emblème de chaque côté."""
    f = app.font_t
    txt = app.tr('title')
    base = f.render(txt, True, (255, 255, 255))
    w, h = base.get_size()
    grad = pygame.Surface((w, h))
    for y in range(h):                                   # laiton : clair en haut, rouille en bas
        t = y / max(1, h - 1)
        c = mix((255, 236, 160), (214, 150, 52), min(1, t * 1.6)) if t < 0.6 else mix((214, 150, 52), (120, 62, 28), (t - 0.6) / 0.4)
        pygame.draw.line(grad, c, (0, y), (w, y))
    metal = base.copy()
    metal.blit(grad, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    em = draw_emblem(int(h * 1.35))
    pad = 8 * Q
    W_, H_ = w + 2 * em.get_width() + 4 * pad, int(h * 1.5)
    S = pygame.Surface((W_, H_), pygame.SRCALPHA)
    plate = pygame.Rect(em.get_width() // 2 + pad, int(h * 0.12), W_ - em.get_width() - 2 * pad, int(h * 1.26))
    pygame.draw.rect(S, (12, 10, 12), plate.inflate(6, 6), border_radius=3 * Q)
    pygame.draw.rect(S, (52, 48, 48), plate, border_radius=3 * Q)
    for y in range(plate.top + 3, plate.bottom - 2, 3 * Q):
        pygame.draw.line(S, (60, 56, 54), (plate.left + 3, y), (plate.right - 4, y))
    hz = pygame.Surface((plate.width - 6, max(4, Q * 3)))
    hz.fill((214, 176, 36))
    for x in range(-12, hz.get_width() + 12, 6 * Q):
        pygame.draw.polygon(hz, (24, 22, 20), [(x, hz.get_height()), (x + 3 * Q, 0), (x + 6 * Q, 0), (x + 3 * Q, hz.get_height())])
    S.blit(hz, (plate.left + 3, plate.top + 3))
    S.blit(hz, (plate.left + 3, plate.bottom - 3 - hz.get_height()))
    pygame.draw.rect(S, (156, 112, 48), plate, 2, border_radius=3 * Q)
    for x in (plate.left + 6 * Q, plate.right - 6 * Q):
        for y in (plate.top + 9 * Q, plate.bottom - 9 * Q):
            pygame.draw.circle(S, (170, 150, 120), (x, y), max(2, Q + 1))
    tx, ty = (W_ - w) // 2, plate.centery - h // 2
    sh = f.render(txt, True, (14, 10, 8))
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 3), (3, 3)):
        S.blit(sh, (tx + dx, ty + dy))
    S.blit(metal, (tx, ty))
    S.blit(em, (0, (H_ - em.get_height()) // 2))
    S.blit(pygame.transform.flip(em, True, False), (W_ - em.get_width(), (H_ - em.get_height()) // 2))
    return S

def main():
    try:
        _main()
    except Exception:
        import traceback
        try:
            with open(os.path.join(data_dir(), 'plantage.txt'), 'w', encoding='utf-8') as f:
                traceback.print_exc(file=f)
        except Exception:
            pass
        raise


def _main():
    app = App()
    for i in range(pygame.joystick.get_count()):
        app.add_joy(pygame.joystick.Joystick(i))
    app.run()


if __name__ == '__main__':
    main()
