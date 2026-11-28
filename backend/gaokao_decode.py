"""Shared vocabulary and decoding for the high-school exercise readers."""
from itertools import permutations
import re

from backend.gaokao_scope import FAMILIES, compile_code

FAMILY = list(FAMILIES)
ROLES = list(dict.fromkeys(k for spec in FAMILIES.values() for k in spec.roles))
SIGNED = {('quadratic_vertex','c'),('cubic_tangent','b'),('cubic_tangent','x0'),('arithmetic_sum','d')}
SPEED = r'(?:m/s(?![²^])|米/秒(?![²^]))'
SECONDS = r'(?:秒|s\b)'
OHM = r'(?:Ω|欧姆)'
UNIT_CANDIDATES = {
    'motion_speed':{'v':SPEED,'a':r'(?:m/s(?:²|\^2)|米/秒(?:²|\^2))','t':SECONDS},
    'motion_distance':{'v':SPEED,'a':r'(?:m/s(?:²|\^2)|米/秒(?:²|\^2))','t':SECONDS},
    'friction_speed':{'m':'kg','force':'N','length':r'm(?![a-zA-Z/])'},
    'sticky':{'m':'kg','other':'kg','u':SPEED},
    'series_current':{'r1':OHM,'r2':OHM,'v':r'(?:V|伏)'},
    'parallel_current':{'r1':OHM,'r2':OHM,'v':r'(?:V|伏)'},
    'magnetic_radius':{'mass':r'(?:g\b|克)','speed':SPEED,'charge':'mC','field':'T'},
    'induction':{'start':r'(?:mWb|毫韦伯)','finish':r'(?:mWb|毫韦伯)','time':SECONDS,'turns':'匝'},
    'gas_volume':{'v':r'(?:L|升)','p':r'(?:kPa|千帕)','final':r'(?:kPa|千帕)'},
    'wave_speed':{'wavelength':r'(?:cm|厘米)','freq':r'(?:Hz\b)'},
    'double_slit':{'wavelength':r'(?:nm|纳米)','screen':r'(?:m\b|米)','gap':r'(?:mm|毫米)'},
    'gravity_orbit':{'mu':r'km³/s²','radius':r'km(?![³^])'},
    'photoelectric':{'energy':'eV','work':'eV'},
    'triangle_side':{'angle':r'(?:°|度)'},
}


def unit_matches(text, family, role, span):
    pattern = UNIT_CANDIDATES.get(family, {}).get(role)
    if pattern is None:
        return True
    start, end = span
    tail = text[end:].lstrip()
    if re.match(pattern, tail):
        return True
    # The units can be expressed by a rate in the sentence instead of a suffix.
    clause = re.split(r'[，,。；;：:\n]', text[:start])[-1]
    if family in ('motion_speed', 'motion_distance') and role == 'a':
        return bool(re.match(SPEED, tail) and re.search(r'每秒(?:钟)?[^，。；\d]*(?:加|快|增)[^，。；\d]*$', clause))
    if family == 'wave_speed' and role == 'freq':
        return bool('每秒' in clause and re.match(r'次|个\s*(?:波长|周期|波峰)', tail))
    return False


def plan(text,family,points,guesses):
    chosen={}
    spans={}
    roles=FAMILIES[family].roles
    for role in roles:
        a,b=points[guesses[ROLES.index(role)]]
        if (family,role) in SIGNED and text[a-1:a]=='-':
            a-=1
        spans[role]=[a,b]
        chosen[role]=int(text[a:b])
    if len({tuple(span) for span in spans.values()})!=len(roles):
        raise ValueError('Multiple roles assigned the same occurrence')
    return compile_code(family,chosen),spans


def constrained_points(text,family,points,logits, *, require_units=False):
    if not points or len(points)>14:
        raise ValueError('Unsupported number of input quantities')
    roles=FAMILIES[family].roles
    permitted={}
    for role in roles:
        compatible = {key for key, span in points.items() if unit_matches(text, family, role, span)}
        permitted[role] = compatible if require_units else compatible or set(points)
        if not permitted[role]:
            raise ValueError(f'Missing compatible quantity for {role}')
    if family in ('motion_speed', 'motion_distance'):
        # In a rate clause, the speed increment is an acceleration, not an initial speed.
        increment = {key for key in permitted['a'] if re.match(SPEED, text[points[key][1]:].lstrip())}
        if permitted['v'] - increment:
            permitted['v'] -= increment

    def score(selection):
        return sum(logits[ROLES.index(role)][k] for role,k in zip(roles,selection,strict=True))
    feasible=(selection for selection in permutations(points,len(roles))
              if all(k in permitted[role] for role,k in zip(roles,selection,strict=True)))
    selection=max(feasible,key=score,default=None)
    if selection is None:
        raise ValueError('Cannot bind independent quantities with compatible units')
    selected=dict(zip(roles,selection,strict=True))
    if family in ('series_current','parallel_current'):
        selected['r1'],selected['r2']=sorted((selected['r1'],selected['r2']))
    return [selected.get(role) for role in ROLES]
